#!/bin/bash

# Prompt user for the input file
read -p "Enter the path to the .txt file: " filePath

# Prompt user for the output directory
read -p "Enter the directory where you want to save the .cer files: " outputDir

# Check if input file exists
if [[ ! -f "$filePath" ]]; then
  echo "File not found!"
  exit 1
fi

# Check if output directory exists, create if it doesn't
if [[ ! -d "$outputDir" ]]; then
  mkdir -p "$outputDir"
fi

# Initialize certificate counter
certCount=1

# Extract and process data
sed -n '/<data>/,/<\/data>/p' "$filePath" | 
sed 's/<data>/-----BEGIN CERTIFICATE-----/;s/<\/data>/-----END CERTIFICATE-----/;s/^[ \t]*//' |
awk '$1=$1' | 
awk -v dir="$outputDir" '
  /-----BEGIN CERTIFICATE-----/ {flag=1; cert=dir "/certificate_" cert_count ".cer"; cert_count++}
  /-----END CERTIFICATE-----/ {flag=0; print > cert}
  flag {print > cert}
' cert_count=$certCount

# Process each .cer file to rename it based on the Common Name (CN)
for cert in "$outputDir"/certificate_*.cer; do
  if [[ -f "$cert" ]]; then
    # Extract the Common Name (CN) using openssl
    cn=$(openssl x509 -in "$cert" -noout -subject | sed -n 's/^.*CN=\([^/]*\).*$/\1/p')

    # If CN is found, rename the file
    if [[ -n "$cn" ]]; then
      mv "$cert" "$outputDir/${cn}.cer"
    fi
  fi
done

echo "Certificates have been saved and renamed based on their Common Name (CN) in $outputDir."