$ErrorActionPreference = 'Stop'
$reportRoot = 'C:\Users\gkbm2\Desktop\transladodeinfo\erasmus\TFG\TFG_trabajo'
$reportInput = Join-Path $reportRoot 'output\informe_caso_sin_bateria_5_2\Instalacion_sin_bateria_apartados_5_2_1_a_5_2_7.docx'
$reportRender = Join-Path $reportRoot 'tmp\restructurar_caso_5_2\render'
New-Item -ItemType Directory -Path $reportRender -Force | Out-Null
$reportPdf = Join-Path $reportRender 'Caso_sin_bateria.pdf'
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
    $reportHeadings = @()
    foreach ($reportParagraph in $reportDoc.Paragraphs) {
        $reportText = $reportParagraph.Range.Text.Trim()
        if ($reportText -match '^5\.2\.[1-7] ') {
            $reportHeadings += [PSCustomObject]@{titulo=$reportText;pagina=$reportParagraph.Range.Information(3)}
        }
    }
    $reportDoc.ExportAsFixedFormat($reportPdf, 17)
    [PSCustomObject]@{paginas=$reportPages;apartados=$reportHeadings} |
        ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $reportRender 'paginacion.json') -Encoding utf8
    Write-Output "Paginas: $reportPages"
    $reportHeadings | Format-Table -AutoSize
} finally {
    if ($null -ne $reportDoc) { $reportDoc.Close(0) }
    if ($null -ne $reportWord) { $reportWord.Quit(0) }
}
