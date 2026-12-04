import cv2
import numpy as np
import glob
import os
import yaml
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from print_kiosk.print_formatter import PrintFormatter
from argparse import ArgumentParser
from pprint import pprint
    
def get_args():
    parser = ArgumentParser(prog='Print Kiosk Config Generator',
                    description='Generates a config file and example images for the Print Kiosk')
                    
    parser.add_argument("-f", "--photo_dir",
                        help="Where to pick .jpg files to put in the example photo")
                        
    parser.add_argument("-n", "--no_preview", action="store_true",
                        help="Don't show example photo preview")
                        
    parser.add_argument("-o", "--save_yaml_path",
                        help="Path of yaml file to save the config to")
                        
    parser.add_argument("-i", "--load_yaml_path",
                        help="Path of yaml file to load config from")
                    
    parser.add_argument("--print_format", default="2x6",
                        help="Print size (4x3, 2x6, Polaroid, or 3x2)")
                        
    parser.add_argument("--logo_path",
                        help="Path to logo to add")
                        
    parser.add_argument("-w", "--logo_width_scale", type=float, default=1,
                        help="Ratio of the width that the logo should be")
                        
    parser.add_argument("--h_crop_2x6", type=float, default=1,
                        help="Horizontal crop ratio for photos placed in 2x6")
                        
    parser.add_argument("--v_crop_2x6", type=float, default=1,
                        help="Vertical crop ratio for photos placed in 2x6")
                        
    parser.add_argument("--h_pad", type=float, default=0.04,
                        help="Blank padding added to top and bottom of the print image")
    
    parser.add_argument("--v_pad", type=float, default=0.02,
                        help="Blank padding added to the left and right of the print image")
    parser.add_argument("--h_offset", type=float, default=0,
                        help="Split h_pad between top and bottom (-1 all bottom, 0 centered, +1 all top)")
    parser.add_argument("--v_offset", type=float, default=0,
                        help="Split v_pad between left and right (-1 all right, 0 centered, +1 all left)")

    parser.add_argument("--sideload_dir", type=str, default="",
                        help="Local path on Kiosk to directory to sideload photos (not from Booth) to be printed")
    
    parser.add_argument("--background_color", type=str, default="255,255,255",
                        help="Background color for prints in R,G,B format (default white) or 'from_logo' to average the colors of the edges of the logo")

    return parser.parse_args()
    
    
def write_yaml(yaml_path, config):
    with open(yaml_path, "w") as yaml_file:
        yaml_file.write(yaml.dump(config))


def read_yaml(yaml_path):
    with open(yaml_path, "r") as yaml_file:
        config = yaml.load(yaml_file, Loader=yaml.Loader)
    return config
        
    
def main():
    args = get_args()
    
    if args.load_yaml_path:
        print("Loading config from", args.load_yaml_path)
        config = read_yaml(args.load_yaml_path)
    else:
        if args.logo_path:
            watermark = {
                "enable": True,
                "watermark_path": args.logo_path,
                "logo_width_scale": args.logo_width_scale
                }
        else:
            watermark = None
                
        if args.background_color == "from_logo":
            if watermark is None:
                raise ValueError("background_color cannot be from_logo if no logo is provided")
            logo_image = cv2.imread(args.logo_path)
            x_max = logo_image.shape[0] - 1
            y_max = logo_image.shape[1] - 1
            edges = np.concatenate([
                logo_image[0, :, :],
                logo_image[:, 0, :],
                logo_image[x_max, :, :],
                logo_image[:, y_max, :]
            ], axis=0
            )
            avg_edge_color = np.average(edges, axis=0)
            background_color = tuple(map(int, avg_edge_color))
        else:
            background_color = tuple(map(int, args.background_color.split(",")))

        config = {
                "print_format": args.print_format,
                "h_crop_2x6": args.h_crop_2x6,
                "v_crop_2x6": args.v_crop_2x6,
                "h_pad": args.h_pad,
                "v_pad": args.v_pad,
                "h_offset": args.h_offset,
                "v_offset": args.v_offset,
                "watermark": watermark,
                "background_color": background_color
            }
        if args.sideload_dir:
            config["sideload_dir"] = args.sideload_dir
        
    print("Config:")
    pprint(config)
    if args.save_yaml_path:
        print("Saving config to", args.save_yaml_path)
        write_yaml(args.save_yaml_path, config)
    
    formatter = PrintFormatter(**config)
        
    if args.photo_dir:
        photos = glob.glob(os.path.join(args.photo_dir, "*.jpg"))
        assert len(photos) >= formatter.num_photos()
        print(f"Found {len(photos)}, using {formatter.num_photos()} in {args.photo_dir}")
        
        out_image, preview_image = formatter.format_print(photos[:formatter.num_photos()])
        print("Writing preview to preview.jpg")
        cv2.imwrite("preview.jpg", preview_image)
        cv2.imwrite("print.jpg", out_image)
        if not args.no_preview:
            cv2.imshow("Preview", preview_image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
    
    
if __name__ == "__main__":
    main()
    
