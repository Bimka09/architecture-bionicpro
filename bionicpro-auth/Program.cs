using BionicProAuth.Middleware;
using BionicProAuth.Repositories;
using BionicProAuth.Services;
using Minio;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddDataProtection();
builder.Services.AddScoped<TokenProtector, TokenProtector>();
builder.Services.AddScoped<ReportsRepository, ReportsRepository>();
builder.Services.AddSingleton<IMinioClient>(_ =>
{
    var configuration = _.GetRequiredService<IConfiguration>();

    return new MinioClient()
        .WithEndpoint(configuration["Minio:Endpoint"])
        .WithCredentials(
            configuration["Minio:AccessKey"],
            configuration["Minio:SecretKey"])
        .WithSSL(
            bool.Parse(configuration["Minio:UseSSL"] ?? "false"))
        .Build();
});

builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

builder.Services.AddHttpClient<KeycloakService, KeycloakService>(client =>
{
    client.Timeout = TimeSpan.FromSeconds(30);
});

builder.Services.AddCors(options =>
{
    options.AddPolicy("ReactApp", policy =>
    {
        policy.WithOrigins("http://localhost:3000")
              .AllowCredentials()
              .AllowAnyHeader()
              .AllowAnyMethod();
    });
});

var app = builder.Build();


    app.UseSwagger();
    app.UseSwaggerUI();


app.UseHttpsRedirection();
app.UseCors("ReactApp");
app.UseMiddleware<SessionMiddleware>();
app.UseAuthorization();
app.MapControllers();

app.Run();