using Microsoft.Extensions.DependencyInjection;

namespace Fiap.TechChallenge.Hackathon.Notificacao.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(this IServiceCollection services)
    {
        // Cada dependência externa entra aqui com a sua verificação, lida por /health/ready.
        services.AddHealthChecks();

        return services;
    }
}
