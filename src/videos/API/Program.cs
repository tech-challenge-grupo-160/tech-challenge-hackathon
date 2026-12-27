using Fiap.TechChallenge.Hackathon.Videos.Api;
using Fiap.TechChallenge.Hackathon.Videos.Application;
using Fiap.TechChallenge.Hackathon.Videos.Infrastructure;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddApplication();
builder.Services.AddInfrastructure();

var app = builder.Build();

app.MapHealthEndpoints();

await app.RunAsync();
