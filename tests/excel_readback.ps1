# Only open the two locally generated XLSX downloads in a synthetic UI evidence batch.
param([Parameter(Mandatory=$true)][string]$Batch)
$ErrorActionPreference='Stop'
if ($Batch -notmatch '^\d+$') {throw 'Invalid UI batch'}
$Base=(Resolve-Path -LiteralPath "docs/evidence/rc6/$Batch").Path
$app=New-Object -ComObject Excel.Application
$own=$false
try {
    if ($app.Visible -or $app.Workbooks.Count -ne 0) {throw 'Cannot verify an isolated Excel instance'}
    $own=$true
    $app.DisplayAlerts=$false
    $app.AutomationSecurity=3
    foreach ($v in @(1,3)) {
        $file=@(Get-ChildItem -LiteralPath "$Base/v$v" -File -Filter "budget-v$v-*.xlsx")
        if ($file.Count -ne 1) {throw 'Expected one workbook'}
        $hash=(Get-FileHash -LiteralPath $file[0].FullName -Algorithm SHA256).Hash
        $job=Get-Content -Raw -Encoding UTF8 -LiteralPath "$Base/v$v/job.json" | ConvertFrom-Json
        $entry=@($job.files | Where-Object {$_.name -eq $file[0].Name})
        if ($entry.Count -ne 1 -or $hash -ne $entry[0].sha) {throw 'Unexpected workbook hash'}
        $book=$app.Workbooks.Open($file[0].FullName,0,$true)
        try {
            $sheet=$book.Worksheets.Item(1)
            $sheet.Calculate()
            $balance=if ($v -eq 1) {4020} else {3920}
            $expense=9800-$balance
            if (!$book.ReadOnly -or $sheet.Range('B5').Value2 -ne 9800 -or $sheet.Range('C5').Value2 -ne $expense -or $sheet.Range('D5').Value2 -ne $balance -or [Math]::Abs($sheet.Range('E5').Value2-$balance/9800.0) -gt 0.0000001) {throw 'Recalculation mismatch'}
            if (!$sheet.Range('E5').HasFormula -or $sheet.ChartObjects().Count -lt 1) {throw 'Missing formula or chart'}
            Write-Output "PASS Excel $($app.Version) v$v $balance $($sheet.Range('E5').Value2) $($sheet.Range('E5').Formula)"
        } finally {
            $book.Close($false)
            [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($book)
        }
        if ($hash -ne (Get-FileHash -LiteralPath $file[0].FullName -Algorithm SHA256).Hash) {throw 'Input was modified'}
    }
} finally {
    if ($own) {$app.Quit()}
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
