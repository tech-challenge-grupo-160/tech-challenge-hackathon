# Contexto de build: raiz do repositório.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /repo

COPY ["Directory.Build.props", "Directory.Packages.props", "./"]
COPY ["src/notificacao/Worker/Fiap.TechChallenge.Hackathon.Notificacao.Worker.csproj", "src/notificacao/Worker/"]
COPY ["src/notificacao/Application/Fiap.TechChallenge.Hackathon.Notificacao.Application.csproj", "src/notificacao/Application/"]
COPY ["src/notificacao/Domain/Fiap.TechChallenge.Hackathon.Notificacao.Domain.csproj", "src/notificacao/Domain/"]
COPY ["src/notificacao/Infrastructure/Fiap.TechChallenge.Hackathon.Notificacao.Infrastructure.csproj", "src/notificacao/Infrastructure/"]
RUN dotnet restore "src/notificacao/Worker/Fiap.TechChallenge.Hackathon.Notificacao.Worker.csproj"

COPY src/notificacao/ src/notificacao/
RUN dotnet publish "src/notificacao/Worker/Fiap.TechChallenge.Hackathon.Notificacao.Worker.csproj" -c Release -o /app/publish --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0-alpine AS runtime
WORKDIR /app

EXPOSE 8080
ENV ASPNETCORE_HTTP_PORTS=8080

COPY --from=build /app/publish .

USER app
ENTRYPOINT ["dotnet", "Fiap.TechChallenge.Hackathon.Notificacao.Worker.dll"]
