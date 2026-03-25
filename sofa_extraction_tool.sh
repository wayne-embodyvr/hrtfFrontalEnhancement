#!/bin/bash

# Get flags for input and output folders

python sofa_extraction_tool.py -h

while [ $# -gt 0 ] ; do
  case $1 in
    -i | --input_folder) INPUT_FOLDER="$2" ;;
    -o | --output_folder) OUTPUT_FOLDER="$2" ;;

  esac
  shift
done

for f in $INPUT_FOLDER/*.sofa
do
	echo "Extracting contents from file: $f"
	python sofa_extraction_tool.py -input $f -output $OUTPUT_FOLDER
done
