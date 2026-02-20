import os
import xml.etree.ElementTree as ET
import json

def convert_xml_to_json(xml_path, output_dir):
    # Parse XML file
    tree = ET.parse(xml_path)
    root = tree.getroot()
    
    # Create base JSON structure
    json_data = {
        "version": "5.6.0a0",
        "flags": {},
        "shapes": [],
        "imagePath": root.find("filename").text,
        "imageData": None,
        "imageHeight": int(root.find("size/height").text),
        "imageWidth": int(root.find("size/width").text)
    }
    
    # Convert each object to shape
    for obj in root.findall("object"):
        bndbox = obj.find("bndbox")
        shape = {
            "label": obj.find("name").text,
            "points": [
                [int(bndbox.find("xmin").text), int(bndbox.find("ymin").text)],
                [int(bndbox.find("xmax").text), int(bndbox.find("ymax").text)]
            ],
            "group_id": None,
            "description": "",
            "shape_type": "rectangle",
            "flags": {},
            "mask": None
        }
        json_data["shapes"].append(shape)
    
    # Save JSON file
    output_path = os.path.join(output_dir, os.path.splitext(os.path.basename(xml_path))[0] + ".json")
    with open(output_path, "w") as f:
        json.dump(json_data, f, indent=2)
    
    return output_path

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Convert LabelImg XML to JSON format")
    parser.add_argument("input", help="Input XML file or directory")
    parser.add_argument("-o", "--output", default="output", help="Output directory")
    
    args = parser.parse_args()
    
    # Create output directory if not exists
    os.makedirs(args.output, exist_ok=True)
    
    # Process single file or directory
    if os.path.isfile(args.input):
        print(f"Converting {args.input} to JSON...")
        output_path = convert_xml_to_json(args.input, args.output)
        print(f"Saved to {output_path}")
    elif os.path.isdir(args.input):
        print(f"Processing directory {args.input}...")
        for filename in os.listdir(args.input):
            if filename.endswith(".xml"):
                xml_path = os.path.join(args.input, filename)
                print(f"Converting {xml_path}...")
                convert_xml_to_json(xml_path, args.output)
        print(f"All files saved to {args.output}")
    else:
        print(f"Error: {args.input} is not a valid file or directory")