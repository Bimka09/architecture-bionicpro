using BionicProAuth.Repositories;
using Microsoft.AspNetCore.Mvc;
using Minio;

namespace BionicProAuth.Controllers;

[Route("api/[controller]")]
[ApiController]
public class ReportsController : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetClientReport([FromServices] ReportsRepository repository, [FromServices] IMinioClient minio)
    {
        var userId = HttpContext.Items["UserId"]?.ToString()!;
        Console.WriteLine($"UserId requests for report: {userId}");
        var reportUrl = await repository.GetClientReportAsync(HttpContext.Items["UserId"]?.ToString()!);
        return Ok(new
        {
            url = reportUrl
        });
    }
}
