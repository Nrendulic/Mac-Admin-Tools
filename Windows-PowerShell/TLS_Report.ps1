$ReportPath = "C:\Temp\tlsReport-$env:COMPUTERNAME"
New-Item -ItemType Directory -Path $ReportPath -Force | Out-Null

# OS/build information
Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, Version, BuildNumber |
    Export-Csv "$ReportPath\os.csv" -NoTypeInformation

# Installed updates
Get-HotFix |
    Sort-Object InstalledOn |
    Select-Object HotFixID, Description, InstalledOn |
    Export-Csv "$ReportPath\hotfixes.csv" -NoTypeInformation

# Effective Schannel cipher suites, including their priority order
$Index = 0
Get-TlsCipherSuite | ForEach-Object {
    [pscustomobject]@{
        order           = $Index++
        name            = $_.Name
        cipherSuite     = $_.CipherSuite
        baseCipherSuite = $_.BaseCipherSuite
        cipher          = $_.Cipher
        exchange        = $_.Exchange
        certificate     = $_.Certificate
        hash            = $_.Hash
        protocols       = ($_.Protocols -join ",")
    }
} | Export-Csv "$ReportPath\cipherSuites.csv" -NoTypeInformation

# Effective ECC curves
Get-TlsEccCurve |
    Out-File "$ReportPath\eccCurves.txt"

# Effective computer Group Policy
gpresult.exe /scope computer /z > "$ReportPath\gpresult.txt"
gpresult.exe /scope computer /h "$ReportPath\gpresult.html" /f

# Cipher-suite policy registry
reg.exe query `
    "HKLM\SOFTWARE\Policies\Microsoft\Cryptography\Configuration\SSL\00010002" `
    /s > "$ReportPath\cipherPolicy.txt" 2>&1

# Schannel configuration
reg.exe query `
    "HKLM\SYSTEM\CurrentControlSet\Control\SecurityProviders\SCHANNEL" `
    /s > "$ReportPath\schannel.txt" 2>&1

# TLS test against Jamf
curl.exe --tlsv1.2 --tls-max 1.2 -Iv `
    https://yourInstance.jamfcloud.com/ `
    *> "$ReportPath\curlJamf.txt"

Write-Host "Report written to $ReportPath"