#!/bin/bash

inputFile="/path/to/signed/profile.mobileconfig"
outputFile="/path/to/outputFile.mobileconfig"
tempFile="/tmp/temp_output.mobileconfig"
errorLog="/tmp/cms_errors.log"

# Decode CMS
if ! security cms -Di "$inputFile" > "$tempFile" 2> "$errorLog"; then
    echo "Error decoding the profile. See $errorLog for details."
    exit 1
fi

# Format with xmllint
if ! xmllint --format "$tempFile" > "$outputFile"; then
    echo "Error formatting the XML. See $errorLog for details."
    exit 1
fi

echo "Decoding and formatting completed successfully. Output saved to $outputFile."
