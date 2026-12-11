#!/bin/bash

input_file="/path/to/signed/profile.mobileconfig"
output_file="/path/to/outputFile.mobileconfig"
temp_file="/tmp/temp_output.mobileconfig"
error_log="/tmp/cms_errors.log"

# Decode CMS
if ! security cms -Di "$input_file" > "$temp_file" 2> "$error_log"; then
    echo "Error decoding the profile. See $error_log for details."
    exit 1
fi

# Format with xmllint
if ! xmllint --format "$temp_file" > "$output_file"; then
    echo "Error formatting the XML. See $error_log for details."
    exit 1
fi

echo "Decoding and formatting completed successfully. Output saved to $output_file."
