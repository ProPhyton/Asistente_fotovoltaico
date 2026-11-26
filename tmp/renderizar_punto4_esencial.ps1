$ErrorActionPreference = 'Stop'
$reportRoot = 'C:\Users\gkbm2\Desktop\transladodeinfo\erasmus\TFG\TFG_trabajo'
$reportInput = Join-Path $reportRoot 'output\informe_codigo\Punto_4_version_esencial_tecnologias.docx'
$reportRender = Join-Path $reportRoot 'tmp\punto4_tecnologias\render'
New-Item -ItemType Directory -Path $reportRender -Force | Out-Null
$reportWord = $null
$reportDoc = $null
try {
    $reportWord = New-Object -ComObject Word.Application
    $reportWord.Visible = $false
    $reportWord.DisplayAlerts = 0
    $reportWord.AutomationSecurity = 3
    $reportDoc = $reportWord.Documents.Open($reportInput, $false, $true, $false)
    $reportDoc.Repaginate()
    $reportPages = $reportDoc.ComputeStatistics(2)
    $reportMarks = @()
    foreach ($reportParagraph in $reportDoc.Paragraphs) {
        $reportText = $reportParagraph.Range.Text.Trim()
        if ($reportText -match '^4 [1-8]') {
            $reportMarks += [PSCustomObject]@{titulo=$reportText;pagina=$reportParagraph.Range.Information(3)}
        }
    }
    $reportDoc.ExportAsFixedFormat((Join-Path $reportRender 'Punto_4.pdf'),17)
    [PSCustomObject]@{paginas=$reportPages;marcas=$reportMarks} |
        ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $reportRender 'paginacion.json') -Encoding utf8
    Write-Output "Paginas: $reportPages"
    $reportMarks | Format-Table -AutoSize
} finally {
    if ($null -ne $reportDoc) { $reportDoc.Close(0) }
    if ($null -ne $reportWord) { $reportWord.Quit(0) }
}
