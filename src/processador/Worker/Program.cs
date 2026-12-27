using Fiap.TechChallenge.Hackathon.Processador.Worker;
using Fiap.TechChallenge.Hackathon.Processador.Application;
using Fiap.TechChallenge.Hackathon.Processador.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddApplication();
builder.Services.AddInfrastructure();

var app = builder.Build();

app.MapHealthEndpoints();

await app.RunAsync();
