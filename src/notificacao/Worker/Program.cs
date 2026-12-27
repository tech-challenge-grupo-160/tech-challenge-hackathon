using Fiap.TechChallenge.Hackathon.Notificacao.Worker;
using Fiap.TechChallenge.Hackathon.Notificacao.Application;
using Fiap.TechChallenge.Hackathon.Notificacao.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddApplication();
builder.Services.AddInfrastructure();

var app = builder.Build();

app.MapHealthEndpoints();

await app.RunAsync();
