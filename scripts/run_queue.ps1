# Runs a site's plan batches one after another through run_batch.ps1 (one HEC-RAS pass per batch).
# Before each batch it stops if <site>\logs\STOP exists, so a batch that fails its check can halt the queue without killing Ras.exe.
# usage: run_queue.ps1 -M <site dir> -queue "p01|,;p06-p17|T100;p18-p29|T25"   (plans|storms to analyse; ',' = none)
param([string]$M, [string]$queue)
$S=$PSScriptRoot; $q="$M\logs\queue_$(Get-Date -f yyyyMMdd_HHmm).log"
function W($m){ "$(Get-Date -f s) $m" | Add-Content $q }
foreach($item in ($queue -split ';')){ $p,$st=$item -split '\|'
  while (Get-Process Ras -ErrorAction SilentlyContinue) { Start-Sleep 60 }
  if (Test-Path "$M\logs\STOP") { W "STOP file found; queue halted before $p"; break }
  W "start $p (analyse $st)"
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$S\run_batch.ps1" -M $M -plans $p -storms $st
  W "done $p" }
W 'queue finished'
