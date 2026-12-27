# Contexto de build: raiz do repositório.
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /repo

COPY ["Directory.Build.props", "Directory.Packages.props", "./"]
COPY ["src/videos/API/Fiap.TechChallenge.Hackathon.Videos.Api.csproj", "src/videos/API/"]
COPY ["src/videos/Application/Fiap.TechChallenge.Hackathon.Videos.Application.csproj", "src/videos/Application/"]
COPY ["src/videos/Domain/Fiap.TechChallenge.Hackathon.Videos.Domain.csproj", "src/videos/Domain/"]
COPY ["src/videos/Infrastructure/Fiap.TechChallenge.Hackathon.Videos.Infrastructure.csproj", "src/videos/Infrastructure/"]
RUN dotnet restore "src/videos/API/Fiap.TechChallenge.Hackathon.Videos.Api.csproj"

COPY src/videos/ src/videos/
RUN dotnet publish "src/videos/API/Fiap.TechChallenge.Hackathon.Videos.Api.csproj" -c Release -o /app/publish --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0-alpine AS runtime
WORKDIR /app

EXPOSE 8080
ENV ASPNETCORE_HTTP_PORTS=8080

COPY --from=build /app/publish .

USER app
ENTRYPOINT ["dotnet", "Fiap.TechChallenge.Hackathon.Videos.Api.dll"]
