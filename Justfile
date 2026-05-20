# list available commands
default:
    @just --list

# restore NuGet dependencies
install:
    dotnet restore

# build in Release configuration
build:
    dotnet build --configuration Release

# run unit tests
test:
    dotnet test --configuration Release

# check code formatting (fail-fast)
lint:
    dotnet format --verify-no-changes

# auto-format source code
format:
    dotnet format

# full CI pipeline: lint → build → test
ci: lint build test

# remove build artifacts
clean:
    dotnet clean
    rm -rf src/bin src/obj tests/bin tests/obj

# publish native AOT binary
publish:
    dotnet publish src/BirdUp.csproj -c Release -p:PublishAot=true -o publish/

# GitHub CLI helpers
ci-status:
    gh run list --limit 5

ci-watch:
    gh run watch

pr:
    gh pr create --fill

check:
    gh pr checks
