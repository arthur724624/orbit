param([Parameter(Mandatory=$true)][string]$Batch,[ValidateSet('rc4','rc6')][string]$Stage='rc4')
$ErrorActionPreference='Stop'
if ($Batch -notmatch '^[A-Za-z0-9-]+$') { throw "Invalid evidence batch" }
$root=Join-Path (Resolve-Path "docs/evidence/$Stage").Path $Batch
$files=Get-ChildItem -LiteralPath $root -Recurse -File -Filter '*.pptx'
if (!$files) { throw "No slides" }
$app=New-Object -ComObject PowerPoint.Application
$issues=@()
foreach ($file in $files) {
    $folder=Join-Path $file.Directory.FullName ($file.BaseName+'-png')
    if (Test-Path -LiteralPath $folder) { throw "Already exported" }
    $deck=$app.Presentations.Open($file.FullName,-1,0,0)
    try {
        $deck.Export($folder,'PNG',1280,720)
        $total=(Get-ChildItem -LiteralPath $folder -Filter '*.PNG').Count
        if ($total -ne $deck.Slides.Count) { throw "Missing exports" }
        foreach ($slide in $deck.Slides) {
            foreach ($shape in $slide.Shapes) {
                if ($shape.HasTextFrame -eq -1 -and $shape.TextFrame.HasText -eq -1) {
                    $text=$shape.TextFrame.TextRange
                    if ($text.BoundHeight -gt ($shape.Height+2) -or $text.BoundWidth -gt ($shape.Width+2)) {
                        $issues+=($file.Name+' #'+$slide.SlideIndex+' '+$shape.Name+' text exceeds shape')
                    }
                }
            }
        }
        Write-Output ($file.Name+' native slides '+$total)
    } finally { $deck.Close() }
}
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
if ($issues.Count) { $issues; throw 'Inspect text overflow' }