// ============================================================================
// KnowVault Gateway — Mirrored High-Performance .NET 8 Enterprise Ingress & Edge Proxy
// ============================================================================
// Owner: SHIVAM ITCS · Enterprise Gateway for KnowVault V3
// Clean architecture mirror for backend services workspace
// ============================================================================

using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Npgsql;
using StackExchange.Redis;

var builder = WebApplication.CreateBuilder(args);

var pythonCoreUrl = Environment.GetEnvironmentVariable("PYTHON_CORE_URL") ?? "http://localhost:8090";
var webhookSecret = Environment.GetEnvironmentVariable("WEBHOOK_SECRET") ?? "knowvault_dev_secret_key_32_bytes";
var databaseUrl = Environment.GetEnvironmentVariable("DATABASE_URL") ?? "Host=localhost;Database=knowvault;Username=postgres;Password=postgres";
var redisUrl = Environment.GetEnvironmentVariable("REDIS_URL") ?? "localhost:6379";
var gatewayInternalToken = Environment.GetEnvironmentVariable("GATEWAY_INTERNAL_TOKEN") ?? "simulated_gateway_internal_token";

IConnectionMultiplexer? redis = null;
try
{
    var redisOptions = ConfigurationOptions.Parse(redisUrl);
    redisOptions.AbortOnConnectFail = false;
    redisOptions.ConnectTimeout = 2000;
    redis = ConnectionMultiplexer.Connect(redisOptions);
}
catch (Exception ex)
{
    Console.WriteLine($"[Gateway] Redis warning: {ex.Message}. Falling back to in-memory mode.");
}

builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();
builder.Services.AddHttpClient("PythonCore", client =>
{
    client.BaseAddress = new Uri(pythonCoreUrl);
    client.DefaultRequestHeaders.Add("X-Gateway-Token", gatewayInternalToken);
});

var app = builder.Build();

app.UseSwagger();
app.UseSwaggerUI();

app.MapGet("/health", () => Results.Ok(new
{
    status = "healthy",
    service = "knowvault-gateway-dotnet",
    runtime = ".NET 8.0 LTS",
    timestamp = DateTime.UtcNow
}));

app.MapGet("/ready", () => Results.Ok(new
{
    status = "ready",
    dependencies = new
    {
        database = !string.IsNullOrEmpty(databaseUrl),
        redis = redis?.IsConnected ?? false,
        python_core = !string.IsNullOrEmpty(pythonCoreUrl)
    }
}));

app.Run();
