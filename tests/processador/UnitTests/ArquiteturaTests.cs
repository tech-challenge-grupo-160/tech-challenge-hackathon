using System.Reflection;
using FluentAssertions;

namespace Fiap.TechChallenge.Hackathon.Processador.UnitTests;

public class ArquiteturaTests
{
    private const string Hackathon = "Fiap.TechChallenge.Hackathon.";
    private const string Servico = Hackathon + "Processador.";

    [Fact]
    public void Domain_NaoDeveDependerDeOutraCamadaNemDeFramework()
    {
        // O coletor de cobertura acrescenta "netstandard" à DLL instrumentada.
        Referencias("Domain")
            .Where(nome => nome != "netstandard")
            .Should().OnlyContain(nome => nome.StartsWith("System."));
    }

    [Fact]
    public void Application_DeveDependerSomenteDoDomain()
    {
        Referencias("Application")
            .Where(nome => nome.StartsWith(Hackathon))
            .Should().BeSubsetOf([Servico + "Domain"]);
    }

    [Theory]
    [InlineData("Infrastructure")]
    [InlineData("Worker")]
    public void Servico_NaoDeveDependerDeOutroServico(string camada)
    {
        Referencias(camada)
            .Where(nome => nome.StartsWith(Hackathon))
            .Should().OnlyContain(nome => nome.StartsWith(Servico));
    }

    private static IEnumerable<string> Referencias(string camada) =>
        Assembly.Load(Servico + camada).GetReferencedAssemblies().Select(assembly => assembly.Name!);
}
