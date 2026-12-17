# Runs a batch of plans of one site in ONE HEC-RAS pass and files each result as soon as it is written.
# HEC-RAS 7.0.2 "Ras.exe -c" computes every plan listed in the .prj (and clears their old results), so the .prj is
# cut to the batch plans for the run and restored afterwards. Each finished <Name>.pXX.hdf is copied to its
# results/<storm>/pXX_<id>.hdf path from results/plans.csv. At the end the loss-response tables/plots are rebuilt.
param([Parameter(Mandatory=$true)][string]$M, [string]$plans='p30-p41,p18-p29', [string]$storms='T2,T25')
# Interpreters: HECRAS_EXE (default: HEC-RAS 7.0.2 in Program Files (x86)) and H5PY_PYTHON (a Python with h5py; default: python)
$RasExe=if($env:HECRAS_EXE){$env:HECRAS_EXE}else{Join-Path ${env:ProgramFiles(x86)} 'HEC\HEC-RAS\7.0.2\Ras.exe'}
$N=(Get-Content "$M\site.json" -Raw | ConvertFrom-Json).name; $R="$M\ras"; $S=$PSScriptRoot; $py=if($env:H5PY_PYTHON){$env:H5PY_PYTHON}else{'python'}
New-Item -ItemType Directory -Force "$M\logs" | Out-Null
$log="$M\logs\batch_$(Get-Date -f yyyyMMdd_HHmm).log"; function W($m){ "$(Get-Date -f s) $m" | Add-Content $log }
$list=@(); foreach($seg in $plans -split ','){ $a,$b=$seg -split '-'; $i=[int]$a.Substring(1); $j=if($b){[int]$b.Substring(1)}else{$i}; foreach($k in $i..$j){ $list+=('p{0:D2}' -f $k) } }
$miss=$list | ? { -not (Test-Path "$R\$N.$_") }; if($miss){ W "ABORT: plan files missing: $($miss -join ' ') (run make_plans.py)"; New-Item -ItemType File -Force "$M\logs\STOP" | Out-Null; exit 1 }
$cat=@{}; Import-Csv "$M\results\plans.csv" | % { $cat[$_.plan]=$_ }
while (Get-Process Ras -ErrorAction SilentlyContinue) { W 'waiting for another Ras.exe to exit'; Start-Sleep 60 }
Copy-Item "$R\$N.prj" "$M\logs\$N.prj.before_batch" -Force
$L=[IO.File]::ReadAllText("$R\$N.prj") -split "`r`n"
$head=$L | ? { $_ -notmatch '^Plan File=' }; $i=[array]::IndexOf($head,($head | ? { $_ -match '^Unsteady File=' } | Select -Last 1))
$new=$head[0..$i] + ($list | % { "Plan File=$_" }) + $head[($i+1)..($head.Count-1)]
$new=$new | % { if ($_ -match '^Current Plan=') { "Current Plan=$($list[0])" } else { $_ } }
[IO.File]::WriteAllText("$R\$N.prj", ($new -join "`r`n"))
W "batch: $($list -join ' ')"
$t0=Get-Date; $done=@{}
$a='-c -hideCompute "' + "$R\$N.prj" + '" "' + "$R\$N.$($list[0])" + '"'
$pr=Start-Process -FilePath $RasExe -ArgumentList $a -WorkingDirectory $R -PassThru
function Grab { foreach($p in $list){ $f="$R\$N.$p.hdf"
  if(-not $done[$p] -and (Test-Path $f) -and (Get-Item $f).LastWriteTime -gt $t0){ Start-Sleep 5
    $dst=Join-Path $M ($cat[$p].result_file -replace '/','\'); New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    Copy-Item $f $dst -Force; $done[$p]=1; W "saved $p -> $($cat[$p].result_file) ($([int]((Get-Date)-$t0).TotalMinutes) min)" } } }
while (-not $pr.HasExited) { Grab; Start-Sleep 15 }
Start-Sleep 10; Grab
W "Ras.exe exited ($($pr.ExitCode)); saved $($done.Count) of $($list.Count)"
& python -I "$S\fixprj.py" $R $N p02 | Out-Null; W 'prj restored to all plans'
foreach($st in ($storms -split ',' | ? { $_ })){
  & $py "$S\scen_analyze.py" $M $st *>> $log
  & $py "$S\scen_plot.py" "$M\results\$st\scen_results_$st.csv" "$M\results\$st\loss_response_$st.png" *>> $log }
W 'batch finished'
