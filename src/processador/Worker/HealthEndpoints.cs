using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.Diagnostics.HealthChecks;

namespace Fiap.TechChallenge.Hackathon.Processador.Worker;

public static class HealthEndpoints
{
    public static void MapHealthEndpoints(this WebApplication app)
    {
        // Só diz que o processo responde: uma dependência fora do ar não deve reiniciar o pod.
        app.MapHealthChecks("/health/live", new HealthCheckOptions
        {
            Predicate = _ => false
        });

        app.MapHealthChecks("/health/ready", new HealthCheckOptions
        {
            ResponseWriter = EscreverRespostaAsync
        });
    }

    // Sem descrição nem exceção: a mensagem de erro pode revelar host e usuário da dependência.
    private static Task EscreverRespostaAsync(HttpContext context, HealthReport report)
    {
        return context.Response.WriteAsJsonAsync(new
        {
            status = report.Status.ToString(),
            checks = report.Entries.Select(entry => new
            {
                name = entry.Key,
                status = entry.Value.Status.ToString()
            })
        }, context.RequestAborted);
    }
}
