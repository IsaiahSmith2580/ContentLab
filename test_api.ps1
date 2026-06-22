$body = @{
    text = "Artificial intelligence has revolutionized numerous industries, transforming the way we interact with technology and process information. Machine learning algorithms have demonstrated remarkable capabilities in pattern recognition."
} | ConvertTo-Json

try {
    $response = Invoke-WebRequest -Uri "https://contentlab-api.onrender.com/analyze" -Method POST -ContentType "application/json" -Body $body -TimeoutSec 120 -UseBasicParsing
    Write-Host "Status: $($response.StatusCode)"
    Write-Host $response.Content
} catch {
    Write-Host "Error: $($_.Exception.Message)"
}
