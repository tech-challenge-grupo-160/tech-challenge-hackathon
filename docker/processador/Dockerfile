# Contexto de build: raiz do repositório.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /repo

COPY ["Directory.Build.props", "Directory.Packages.props", "./"]
COPY ["src/processador/Worker/Fiap.TechChallenge.Hackathon.Processador.Worker.csproj", "src/processador/Worker/"]
COPY ["src/processador/Application/Fiap.TechChallenge.Hackathon.Processador.Application.csproj", "src/processador/Application/"]
COPY ["src/processador/Domain/Fiap.TechChallenge.Hackathon.Processador.Domain.csproj", "src/processador/Domain/"]
COPY ["src/processador/Infrastructure/Fiap.TechChallenge.Hackathon.Processador.Infrastructure.csproj", "src/processador/Infrastructure/"]
RUN dotnet restore "src/processador/Worker/Fiap.TechChallenge.Hackathon.Processador.Worker.csproj"

COPY src/processador/ src/processador/
RUN dotnet publish "src/processador/Worker/Fiap.TechChallenge.Hackathon.Processador.Worker.csproj" -c Release -o /app/publish --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0-alpine AS runtime
WORKDIR /app

EXPOSE 8080
ENV ASPNETCORE_HTTP_PORTS=8080

COPY --from=build /app/publish .

USER app
ENTRYPOINT ["dotnet", "Fiap.TechChallenge.Hackathon.Processador.Worker.dll"]
