# PowerShell script to add Dependency Track URL to chatbot
# Make sure backend is running on http://127.0.0.1:8000

$baseUrl = "http://127.0.0.1:8000"
$username = "admin"
$password = "admin"

Write-Host "=" -NoNewline; Write-Host "=" * 79
Write-Host "Adding Dependency Track URL to Chatbot"
Write-Host "=" -NoNewline; Write-Host "=" * 79
Write-Host ""

# Step 1: Login
Write-Host "🔐 Logging in..." -ForegroundColor Cyan
$loginBody = @{
    username = $username
    password = $password
} | ConvertTo-Json

try {
    $loginResponse = Invoke-RestMethod -Uri "$baseUrl/auth/login" -Method Post -Body $loginBody -ContentType "application/json"
    $token = $loginResponse.token
    Write-Host "✅ Login successful!" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ Login failed. Make sure backend is running on $baseUrl" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}

# Step 2: Add the URL
Write-Host "📝 Adding Dependency Track documentation URL..." -ForegroundColor Cyan
$headers = @{
    "Authorization" = "Bearer $token"
    "Content-Type" = "application/json"
}

$linkBody = @{
    title = "Dependency Track - Deploy Docker"
    url = "https://docs.dependencytrack.org/getting-started/deploy-docker/"
    username = $null
    password = $null
    space_key = $null
} | ConvertTo-Json

try {
    $addResponse = Invoke-RestMethod -Uri "$baseUrl/config/confluence" -Method Post -Headers $headers -Body $linkBody
    Write-Host "✅ URL added successfully!" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ Failed to add URL" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}

# Step 3: Reindex
Write-Host "🔄 Triggering reindex to scrape the new URL..." -ForegroundColor Cyan
Write-Host "   (This may take a minute...)" -ForegroundColor Yellow
Write-Host ""

try {
    $reindexResponse = Invoke-RestMethod -Uri "$baseUrl/config/confluence/reindex" -Method Post -Headers $headers
    Write-Host "✅ Reindexing completed!" -ForegroundColor Green
    Write-Host "   Total documents: $($reindexResponse.total_documents)" -ForegroundColor Green
    Write-Host "   Successful links: $($reindexResponse.successful_links)" -ForegroundColor Green
    Write-Host "   Failed links: $($reindexResponse.failed_links.Count)" -ForegroundColor Green
    Write-Host ""
} catch {
    Write-Host "❌ Reindexing failed" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}

Write-Host "=" -NoNewline; Write-Host "=" * 79
Write-Host "✅ SUCCESS! The chatbot can now answer questions about Dependency Track!" -ForegroundColor Green
Write-Host "=" -NoNewline; Write-Host "=" * 79
Write-Host ""
Write-Host "Try asking questions like:" -ForegroundColor Cyan
Write-Host "  - How do I deploy Dependency Track with Docker?" -ForegroundColor White
Write-Host "  - What are the Docker deployment requirements?" -ForegroundColor White
Write-Host "  - Which JDBC drivers are included with Dependency-Track?" -ForegroundColor White
