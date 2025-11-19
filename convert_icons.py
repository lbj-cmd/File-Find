from svg2png import convert
import os

assets_dir = 'assets'
for svg_file in ['star_filled.svg', 'star_empty.svg']:
    png_file = svg_file.replace('.svg', '.png')
    svg_path = os.path.join(assets_dir, svg_file)
    png_path = os.path.join(assets_dir, png_file)
    convert(svg_path, png_path, width=16, height=16)
    print(f'Converted {svg_file} to {png_file}')