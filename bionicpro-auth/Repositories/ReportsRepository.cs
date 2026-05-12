using Dapper;
using Minio;
using Minio.DataModel.Args;
using System.Text;
using System.Security.Cryptography;
using CsvHelper;
using System.Globalization;
using Octonica.ClickHouseClient;

namespace BionicProAuth.Repositories;

public class ReportsRepository
{
    private readonly string _connectionString;
    private readonly IConfiguration _configuration;
    private readonly IMinioClient _minio;

    public ReportsRepository(IConfiguration configuration, IMinioClient minioClient)
    {
        _configuration = configuration;
        _connectionString =
            configuration["CLICKHOUSE:CONNECTIONSTRING"]
            ?? throw new Exception( "CLICKHOUSE:CONNECTIONSTRING not configured");

        _minio = minioClient ?? throw new Exception("Minio client not configured");
    }

    public async Task<string> GetClientReportAsync(string clientId, DateTime? from = null, DateTime? to = null)
    {
        var bucket = _configuration["Minio:Bucket"]!;
        var cdnBaseUrl = _configuration["CDN:BaseUrl"]!;

        from ??= DateTime.MinValue;
        to ??= DateTime.MaxValue;

        var objectName = BuildObjectName(clientId, from, to);
        Console.WriteLine($"Object S3: {objectName}");
        var exists = await ObjectExists(bucket, objectName);
        Console.WriteLine($"Object {objectName} {exists}");

        if (!exists)
        {
            var report =  await GetFromClickhouse(clientId, from.Value, to.Value);
            Console.WriteLine($"{objectName} rows  count {report.Count()}");
            await SaveReportToMinio(bucket, objectName, report);
            Console.WriteLine($"{objectName} saved");
        }

        return $"{cdnBaseUrl}/{bucket}/{objectName}";
    }

    private async Task<IEnumerable<AnalyticsDashboardDto>> GetFromClickhouse(string clientId, DateTime from, DateTime to)
    {
        await using var conn = new ClickHouseConnection(_connectionString);
        await conn.OpenAsync();

        var sql = """
        SELECT
            client_id AS ClientId,
            prosthesis_id AS ProsthesisId,
            event_date AS EventDate,
            event_time AS EventTime,
            customer_name AS CustomerName,
            customer_age AS CustomerAge,
            amputation_type AS AmputationType,
            prosthesis_type AS ProsthesisType,
            purchase_date AS PurchaseDate,
            last_training_date AS LastTrainingDate,
            total_movements AS TotalMovements,
            avg_response_time AS AvgResponseTime,
            max_response_time AS MaxResponseTime,
            min_response_time AS MinResponseTime,
            battery_avg_level AS BatteryAvgLevel,
            signal_quality_avg AS SignalQualityAvg,
            actuator_issues AS ActuatorIssues,
            sensor_issues AS SensorIssues,
            battery_issues AS BatteryIssues,
            created_at AS CreatedAt
        FROM bionicpro.analytics_dashboard
        WHERE client_id = @ClientId
          AND event_date >= @From
          AND event_date <= @To
    """;

        from = from < new DateTime(1970, 1, 1)
            ? new DateTime(1970, 1, 1)
            : from;

        to = to > new DateTime(2105, 12, 31)
            ? new DateTime(2105, 12, 31)
            : to;

        var parameters = new
        {
            ClientId = clientId.Trim(), 
            From = from,
            To = to
        };

        var result = await conn.QueryAsync<AnalyticsDashboardDto>(sql, parameters);

        return [.. result];
    }

    private async Task<bool> ObjectExists(string bucket, string objectName)
    {
        try
        {
            await _minio.StatObjectAsync(
                new StatObjectArgs()
                    .WithBucket(bucket)
                    .WithObject(objectName));

            return true;
        }
        catch
        {
            return false;
        }
    }

    private async Task SaveReportToMinio(string bucket, string objectName, IEnumerable<AnalyticsDashboardDto> report)
    {
        await using var memoryStream = new MemoryStream();

        await using (var writer = new StreamWriter(memoryStream, leaveOpen: true))
        await using (var csv = new CsvWriter(writer, CultureInfo.InvariantCulture))
        {
            await csv.WriteRecordsAsync(report);
        }

        memoryStream.Position = 0;

        await _minio.PutObjectAsync(
            new PutObjectArgs()
                .WithBucket(bucket)
                .WithObject(objectName)
                .WithStreamData(memoryStream)
                .WithObjectSize(memoryStream.Length)
                .WithContentType("text/csv"));
    }

    private string BuildObjectName(string clientId, DateTime? from, DateTime? to)
    {
        var normalizedClientId = clientId.Trim().ToLower();
        var raw = $"{normalizedClientId}_{from:yyyyMMdd}_{to:yyyyMMdd}";

        using var sha1 = SHA1.Create();

        var hash =  Convert.ToHexString(
                sha1.ComputeHash(
                    Encoding.UTF8.GetBytes(raw)))
            .ToLower()[..10];

        return $"reports/{DateTime.UtcNow:yyyy/MM}/{normalizedClientId}/{hash}.csv";
    }

}

public class AnalyticsDashboardDto
{
    public string ClientId { get; set; }

    public long ProsthesisId { get; set; }

    public DateOnly EventDate { get; set; }
    public DateTimeOffset EventTime { get; set; }

    public string? CustomerName { get; set; }
    public int? CustomerAge { get; set; }

    public string? AmputationType { get; set; }
    public string? ProsthesisType { get; set; }

    public DateOnly PurchaseDate { get; set; }
    public DateOnly? LastTrainingDate { get; set; }

    public long? TotalMovements { get; set; }

    public double? AvgResponseTime { get; set; }
    public double? MaxResponseTime { get; set; }
    public double? MinResponseTime { get; set; }

    public double? BatteryAvgLevel { get; set; }
    public double? SignalQualityAvg { get; set; }

    public int? ActuatorIssues { get; set; }
    public int? SensorIssues { get; set; }
    public int? BatteryIssues { get; set; }

    public DateTimeOffset CreatedAt { get; set; }
}


