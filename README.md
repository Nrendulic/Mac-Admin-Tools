# Mac Admin Tools

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Helper scripts for the administrator's own workstation: inspect certificates and signed configuration profiles, check Jamf Cloud network addresses, report Apple Apps and Books (VPP) license assignments, and audit TLS settings on Windows servers.

## Before you run anything

- **Fill in the placeholders.** Values such as `https://yourInstance.jamfcloud.com`, `yourApiUser` or `yourApiPassword` stand in for your own server, accounts and credentials.
- **Keep credentials out of scripts.** Prefer Jamf Pro API Roles and Clients with only the privileges a script needs, and pass secrets as script parameters, environment variables or prompts rather than saving them in the file.
- **Test first.** Run against a test instance or a test Mac before production. Scripts marked *Destructive* delete data.

Required: Python 3.9 or later; `VPP_App_Assignments_Report.py` also needs `requests`. PowerShell scripts run on Windows PowerShell 5.1 or PowerShell 7.

## Contents

<!-- CONTENTS:START -->
### [Certificates-Profiles](Certificates-Profiles)

Inspect certificates and signed profiles.

| File | What it does |
|---|---|
| [`Decode_Profiles_With_Validation.sh`](Certificates-Profiles/Decode_Profiles_With_Validation.sh) | Decode a signed .mobileconfig to formatted XML, with error checks |
| [`Extract_Certificates.sh`](Certificates-Profiles/Extract_Certificates.sh) | Split a PEM bundle into one file per certificate, named by CN |

### [Misc](Misc)

General-purpose Python.

| File | What it does |
|---|---|
| [`Password_Hash.py`](Misc/Password_Hash.py) | Salted PBKDF2-SHA256 password hash example |

### [Network](Network)

Network checks for Jamf Cloud.

| File | What it does |
|---|---|
| [`Check_Jamf_Pro_IPs.py`](Network/Check_Jamf_Pro_IPs.py) | Reverse-lookup (PTR) a list of Jamf Cloud IP addresses |
| [`NSLookup_Hosts.py`](Network/NSLookup_Hosts.py) | Reverse-lookup a list of IP addresses and sort them by AWS region |

### [VPP-Reporting](VPP-Reporting)

Apple Apps and Books (VPP) reporting.

| File | What it does |
|---|---|
| [`VPP_App_Assignments_Report.py`](VPP-Reporting/VPP_App_Assignments_Report.py) | Report VPP license counts and device assignments per app from a content token |

### [Windows-PowerShell](Windows-PowerShell)

Windows server checks.

| File | What it does |
|---|---|
| [`TLS_Report.ps1`](Windows-PowerShell/TLS_Report.ps1) | Export OS build, hotfixes, SCHANNEL protocol settings and cipher suites to CSV |
<!-- CONTENTS:END -->

## License

[MIT](LICENSE). Provided as-is, without warranty. These are personal scripts, not official Jamf products.
