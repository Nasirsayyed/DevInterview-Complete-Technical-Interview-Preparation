# syntax=docker/dockerfile:1
# DevInterview API. Build from the repository root:  docker build -f backend/Dockerfile -t devinterview/api .
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src
COPY backend/Directory.Build.props backend/Directory.Packages.props backend/DevInterview.sln backend/
COPY backend/src/DevInterview.Domain/DevInterview.Domain.csproj backend/src/DevInterview.Domain/
COPY backend/src/DevInterview.Contracts/DevInterview.Contracts.csproj backend/src/DevInterview.Contracts/
COPY backend/src/DevInterview.Application/DevInterview.Application.csproj backend/src/DevInterview.Application/
COPY backend/src/DevInterview.Infrastructure/DevInterview.Infrastructure.csproj backend/src/DevInterview.Infrastructure/
COPY backend/src/DevInterview.API/DevInterview.API.csproj backend/src/DevInterview.API/
RUN dotnet restore backend/src/DevInterview.API/DevInterview.API.csproj
COPY backend/src backend/src
# Seed content packs are linked into the API output from scripts/SeedData.
COPY scripts/SeedData scripts/SeedData
RUN dotnet publish backend/src/DevInterview.API/DevInterview.API.csproj -c Release -o /app --no-restore /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
# The Docker code-execution provider shells out to the docker CLI (daemon access is granted at run time).
# The static CLI binary is copied from the official image, so no package manager is needed.
COPY --from=docker:27-cli /usr/local/bin/docker /usr/local/bin/docker
WORKDIR /app
COPY --from=build /app .
ENV ASPNETCORE_URLS=http://+:8080 \
    DOTNET_RUNNING_IN_CONTAINER=true
EXPOSE 8080
# Liveness/readiness: probe GET /health from the orchestrator (the runtime image has no curl).
ENTRYPOINT ["dotnet", "DevInterview.API.dll"]
