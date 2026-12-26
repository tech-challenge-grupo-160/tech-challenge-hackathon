"""Spike F5-06: o que o Learner Lab permite para S3, e-mail e ffmpeg.

O mesmo arquivo roda em tres lugares: contra o LocalStack, em um container
contra a AWS e em um pod no EKS (com a LabRole). Imprime uma tabela e termina
com codigo 1 se algo falhar.
"""
import json
import os
import shutil
import smtplib
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

LOCAL = os.environ.get("LOCAL") == "1"
BUCKET = os.environ["BUCKET"]
REGIAO = "us-east-1"
ORIGEM = "http://localhost:3000"
resultados = []
# Id da conta dona do bucket, enviado em toda chamada: nome de bucket e global, e
# sem isto os testes poderiam gravar em um bucket homonimo de outra conta.
DONO = {}

cfg = Config(signature_version="s3v4", s3={"addressing_style": "path" if LOCAL else "virtual"})
s3 = boto3.client("s3", region_name=REGIAO, config=cfg)


def teste(nome, funcao, falha="FALHOU"):
    """Roda um teste e registra o resultado; uma falha nao impede os demais."""
    try:
        situacao, detalhe = "OK", funcao() or ""
    except Pular as e:
        situacao, detalhe = "PULADO", str(e)
    except ClientError as e:
        situacao, detalhe = falha, f"{e.operation_name}: {e.response['Error']['Code']}"
    except Exception as e:  # noqa: BLE001 - o objetivo e relatar qualquer erro
        situacao, detalhe = falha, f"{type(e).__name__}: {e}"
    detalhe = " ".join(detalhe.split()).replace("|", "/")[:220]
    resultados.append((nome, situacao, detalhe))
    print(f"[{situacao}] {nome} - {detalhe}", flush=True)
    return situacao == "OK"


class Pular(Exception):
    pass


def so_na_aws():
    if LOCAL:
        raise Pular("o LocalStack nao reproduz isto")


def http(url, metodo="GET", dados=None, cabecalhos=None):
    req = urllib.request.Request(url, data=dados, method=metodo, headers=cabecalhos or {})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def exigir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)


# ---------------------------------------------------------------- identidade


def identidade():
    quem = boto3.client("sts", region_name=REGIAO).get_caller_identity()
    DONO["ExpectedBucketOwner"] = quem["Account"]
    arn = quem["Arn"]
    return "papel: " + arn.split(":", 5)[5].split("/")[1 if "/" in arn else 0]


# ------------------------------------------------------------------------ S3


def criar_bucket():
    try:
        s3.head_bucket(Bucket=BUCKET, ExpectedBucketOwner=DONO["ExpectedBucketOwner"])
        return "ja existia"
    except ClientError as e:
        if e.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
    s3.create_bucket(Bucket=BUCKET)
    s3.get_waiter("bucket_exists").wait(Bucket=BUCKET)
    return "criado pela API"


def bloquear_publico():
    s3.put_public_access_block(Bucket=BUCKET, ExpectedBucketOwner=DONO["ExpectedBucketOwner"], PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True,
        "BlockPublicPolicy": True, "RestrictPublicBuckets": True})


def expiracao():
    s3.put_bucket_lifecycle_configuration(Bucket=BUCKET, ExpectedBucketOwner=DONO["ExpectedBucketOwner"], LifecycleConfiguration={"Rules": [
        {"ID": "expira", "Status": "Enabled", "Filter": {"Prefix": ""}, "Expiration": {"Days": 7}}]})


def cors():
    s3.put_bucket_cors(Bucket=BUCKET, ExpectedBucketOwner=DONO["ExpectedBucketOwner"], CORSConfiguration={"CORSRules": [
        {"AllowedMethods": ["PUT", "GET"], "AllowedOrigins": [ORIGEM], "AllowedHeaders": ["*"]}]})


def url(operacao, chave, segundos=300):
    return s3.generate_presigned_url(operacao, Params={"Bucket": BUCKET, "Key": chave}, ExpiresIn=segundos)


def envio_e_download():
    corpo = os.urandom(1024 * 1024)
    status, texto, _ = http(url("put_object", "teste/a.bin"), "PUT", corpo)
    exigir(status == 200, f"envio respondeu {status} {texto[:120]}")
    tamanho = s3.head_object(
        Bucket=BUCKET, Key="teste/a.bin", ExpectedBucketOwner=DONO["ExpectedBucketOwner"])["ContentLength"]
    exigir(tamanho == len(corpo), f"tamanho {tamanho}")
    status, volta, _ = http(url("get_object", "teste/a.bin"))
    exigir(status == 200 and volta == corpo, f"download respondeu {status}")
    return "1 MB enviado e baixado por URL"


def url_expirada():
    endereco = url("get_object", "teste/a.bin", 1)
    time.sleep(4)
    status, _, _ = http(endereco)
    exigir(status == 403, f"URL vencida respondeu {status}")
    return "URL vencida recusada (403)"


def sem_assinatura():
    so_na_aws()
    status, _, _ = http(url("get_object", "teste/a.bin").split("?")[0])
    exigir(status == 403, f"acesso sem assinatura respondeu {status}")
    return "acesso sem assinatura recusado (403)"


def cors_no_navegador():
    for tentativa in range(5):  # a regra leva alguns segundos para valer
        status, _, cab = http(url("put_object", "teste/a.bin"), "OPTIONS", cabecalhos={
            "Origin": ORIGEM, "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "content-type"})
        liberado = cab.get("Access-Control-Allow-Origin")
        if status == 200 and liberado in (ORIGEM, "*"):
            return "navegador pode enviar direto ao S3"
        time.sleep(3)
    raise AssertionError(f"preflight respondeu {status}, origem liberada: {liberado}")


# -------------------------------------------------------------------- e-mail


def ses():
    so_na_aws()
    c = boto3.client("sesv2", region_name=REGIAO).get_account()
    return f"envio habilitado: {c['SendingEnabled']}; fora do sandbox: {c['ProductionAccessEnabled']}"


def smtp(host, porta):
    def conectar():
        with smtplib.SMTP(host, porta, timeout=10) as s:
            s.starttls()
            return "conexao com TLS aceita; nenhum e-mail enviado"
    return conectar


# -------------------------------------------------------------------- ffmpeg


def rodar(args):
    """Executa e devolve (segundos, segundos de CPU, pico de memoria em MB)."""
    with tempfile.TemporaryFile() as erro:
        inicio = time.monotonic()
        p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=erro, stdin=subprocess.DEVNULL)
        _, estado, uso = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(estado)
        duracao = time.monotonic() - inicio
        if p.returncode:
            erro.seek(0)
            raise RuntimeError(erro.read()[-200:].decode(errors="replace"))
    return duracao, uso.ru_utime + uso.ru_stime, uso.ru_maxrss / 1024


def gerar_video(destino, tamanho, segundos):
    base = destino + ".base.mp4"
    rodar(["ffmpeg", "-y", "-f", "lavfi", "-i", f"testsrc2=s={tamanho}:r=30:d=10",
           "-preset", "ultrafast", "-pix_fmt", "yuv420p", base])
    rodar(["ffmpeg", "-y", "-stream_loop", str(max(segundos // 10 - 1, 0)), "-i", base, "-c", "copy", destino])
    os.remove(base)


def ciclo(tamanho, segundos):
    """O caminho completo do processador: baixar, extrair, compactar e gravar."""
    def executar():
        pasta = tempfile.mkdtemp()
        try:
            origem = f"{pasta}/origem.mp4"
            gerar_video(origem, tamanho, segundos)
            mb = os.path.getsize(origem) / 1e6
            chave = f"teste/{tamanho}.mp4"
            s3.upload_file(origem, BUCKET, chave, ExtraArgs={"ExpectedBucketOwner": DONO["ExpectedBucketOwner"]})
            os.remove(origem)

            t0 = time.monotonic()
            s3.download_file(BUCKET, chave, origem, ExtraArgs={"ExpectedBucketOwner": DONO["ExpectedBucketOwner"]})
            t_baixar = time.monotonic() - t0

            os.mkdir(f"{pasta}/img")
            t_ff, cpu, mem = rodar(["ffmpeg", "-y", "-i", origem, "-vf", "fps=1", f"{pasta}/img/frame_%04d.png"])
            imagens = sorted(os.listdir(f"{pasta}/img"))
            exigir(len(imagens) == segundos, f"{len(imagens)} imagens para {segundos} s")

            t0 = time.monotonic()
            with zipfile.ZipFile(f"{pasta}/r.zip", "w", zipfile.ZIP_STORED) as z:
                for i in imagens:
                    z.write(f"{pasta}/img/{i}", i)
            s3.upload_file(f"{pasta}/r.zip", BUCKET, f"teste/{tamanho}.zip",
                           ExtraArgs={"ExpectedBucketOwner": DONO["ExpectedBucketOwner"]})
            t_zip = time.monotonic() - t0
            zip_mb = os.path.getsize(f"{pasta}/r.zip") / 1e6
            return (f"{segundos} s, {mb:.0f} MB: ffmpeg {t_ff:.1f} s ({cpu:.1f} s de CPU, {mem:.0f} MB de memoria); "
                    f"baixar {t_baixar:.1f} s; zip de {zip_mb:.0f} MB e envio {t_zip:.1f} s")
        finally:
            shutil.rmtree(pasta, ignore_errors=True)
    return executar


def paralelo(segundos):
    """Dois ffmpeg ao mesmo tempo: vale a pena mais de um video por replica?"""
    pasta = tempfile.mkdtemp()
    try:
        gerar_video(f"{pasta}/v.mp4", "1280x720", segundos)
        ps = []
        t0 = time.monotonic()
        for n in "ab":
            os.mkdir(f"{pasta}/{n}")
            ps.append(subprocess.Popen(["ffmpeg", "-y", "-i", f"{pasta}/v.mp4", "-vf", "fps=1", f"{pasta}/{n}/%04d.png"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL))
        codigos = [p.wait() for p in ps]
        exigir(codigos == [0, 0], f"codigos de saida {codigos}")
        return f"dois videos de {segundos} s em 720p juntos: {time.monotonic() - t0:.1f} s"
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def main():
    if not teste("Credencial", identidade):
        sys.exit("Sem credencial valida, nenhum outro teste faz sentido.")
    if teste("Criar bucket pela API", criar_bucket):
        teste("Bloquear acesso publico", bloquear_publico)
        teste("Expiracao de arquivos", expiracao)
        teste("CORS", cors)
        teste("URL pre-assinada", envio_e_download)
        teste("URL vencida", url_expirada)
        teste("Acesso sem assinatura", sem_assinatura)
        teste("CORS no navegador", cors_no_navegador)
    # E-mail: basta um meio funcionar, entao recusa vira aviso, nao falha.
    teste("SES", ses, falha="AVISO")
    if not LOCAL:
        teste("SMTP do SES", smtp("email-smtp.us-east-1.amazonaws.com", 587), falha="AVISO")
        teste("SMTP externo (Gmail)", smtp("smtp.gmail.com", 587), falha="AVISO")
    if os.environ.get("FFMPEG") == "1":
        teste("ffmpeg, video pequeno", ciclo("1280x720", 30))
        teste("ffmpeg, video grande", ciclo("1920x1080", int(os.environ.get("SEGUNDOS_GRANDE", "300"))))
        teste("ffmpeg, dois ao mesmo tempo", lambda: paralelo(30))

    print("\n| Teste | Resultado | Detalhe |\n|---|---|---|")
    for linha in resultados:
        print("| " + " | ".join(linha) + " |")
    falhas = sum(1 for r in resultados if r[1] == "FALHOU")
    print(f"\n{len(resultados)} testes, {falhas} falha(s).")
    print(json.dumps({"falhas": falhas}))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
