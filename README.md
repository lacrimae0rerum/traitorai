[![DOI](https://zenodo.org/badge/538830664.svg)](https://zenodo.org/badge/latestdoi/538830664)


# traitor

A tool to extract morphological traits from images.

## Publication
Traitor is published in Methods in Ecology and Evolution: [Automated extraction of seed morphological traits from images](https://doi.org/10.1111/2041-210X.14127)

## Installation

### Requirements

Python >=3.11,<3.14.

For new users, we recommend Python installation via Conda, an open-source package management system for Python and R, which also includes facilities for environment management. See the official installation guide for further information.

To install Conda (miniconda), visit:
https://conda.io/projects/conda/en/latest/user-guide/install/download.html

### Command-line interface (CLI)

All installation steps and commands should be executed in a command-line interface. We recommend the use of the following CLI:

- Anaconda Prompt (Windows) – This is installed with Miniconda.
- Terminal (Mac)

### Traitor installation via pip

The recommended way to install Traitor is via pip, which enables Traitor to be installed directly from a git repository. Once Conda is installed run the following command in your CLI to install pip:

```bash
conda install git pip
```

Run the following command in your CLI to install Traitor:

```bash
pip install git+https://github.com/TankredO/traitor
```

Test your installation:

```bash
traitor -h
```

### Development installation

Traitor uses [Poetry](https://python-poetry.org/) to manage dependencies. To set up a development environment:

```bash
git clone https://github.com/TankredO/traitor
cd traitor
poetry install
```

Alternatively, with a plain `venv`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

To run the test suite:

```bash
poetry run pytest -v
```

or, with a `.venv` set up directly:

```bash
.venv/bin/python -m pytest -v
```

## Functionality

### Overview

![Overview](./images/overview.png)

All Traitor's functionality can be accessed using the Traitor commandline application in your CLI. Traitor is able to process multiple images simultaneously and extracts and measures traits through a pipeline of four commands: `extract`, `align`, `measure`, and `shape` (the last one experimental).

### Help

Help with information on the commands is easily accessible for Traitor and all its features by adding `-h` after the commands.

#### Examples (enter code in your CLI):

a) Obtain general information about Traitor and its commands:

```bash
traitor -h
```

b) Obtain information on the command extract (same applies to align, measure and shape):

```bash
traitor extract -h
```

### 1. Extract

```
Detect objects and extract their contours/masks from images.

Required options:
  -i, --image_dir DIRECTORY    Directory containing images in JPG, JPEG, PNG
                               or GIF format.
                               [required]
  -o, --out_dir DIRECTORY      A directory with the specified name will be
                               created if it does not exist. By default the
                               directory will be created in the current working
                               directory
                               (/Users/tankred/python_projects/traitor).
                               [required]

Output options:
  -m, --masks_output           Generate mask output for every detected object.
  -b, --bbox_output            Extract bounding boxes for every detected object.
  -u, --contour_output         Generate additional output image with contours to
                               easily check the quality of image segmentation.
  -p, --padding INTEGER        Padding around objects for mask and bounding box
                               outputs.  [default: 5]
  --rm_bg                      Set background pixel in bbox output to 0 (black).

Other options:
  -c, --background_color TEXT  Background color. Can be passed as comma-
                               separated list of RGB values (e.g., "12, 52,
                               128") or alternatively as hex color code (e.g.,
                               "#04245f"). By default the most common color
                               range will be assumed to be the background color.
  -t, --n_proc INTEGER         Number of parallel processes to run. Should not
                               be set higher than the number of CPU cores.
  --adaptive                   EXPERIMENTAL: use adaptive segmentation algorithm
  -h, --help                   Show this message and exit.
```

#### Examples (enter code in your CLI):

a) Run code with minimal requirements. Only a mask with detected objects will be created:

```bash
traitor extract -i "images" -o "images_extracted"
```

b) Directories will be searched for and created in the current working directory. Include the path to specify other directories:

```bash
traitor extract -i "Projects/proj_X/images" -o "Projects/proj_X/images_extracted"
```

c) Run command with all output options. In addition to the mask, this generates an output image with contours drawn for a convenient quality assessment of image segmentation. It also extracts bounding boxes for every object detected with a black background and padding of 10 pixels around objects:

```bash
traitor extract -i "images" -o "images_extracted" -u -b --rm_bg -p 10
```

### 2. Align

```bash
Align contours and extract rotated contours from images.

Required options:
  -i, --image_dir DIRECTORY  Input image directory.  [required]
  -m, --mask_dir DIRECTORY   Input mask directory or extraction output
                             directory. Mask files must be PNG files named
                             <IMAGE_NAME>_mask.png; i.e., for an image file
                             "image_1.jpg" the corresponding mask must be named
                             "image_1_mask.png".  [required]
  -o, --out_dir DIRECTORY    Output directory. Will be created if it does not
                             exist. By default a directory with the name
                             "<IMAGE_DIR>_aligned" will be created in the
                             current working directory
                             (/Users/tankred/python_projects/traitor).

Output options:
  -p, --padding INTEGER      Padding around contours.  [default: 5]

Other options:
  -t, --n_proc INTEGER       Number of parallel processes to run. Should not be
                             set higher than the number of CPU cores.  [default:
                             1]
  -h, --help                 Show this message and exit.
```

#### Examples (enter code in your CLI):

a) Run code with minimal requirements:

```bash
traitor align -i "images" -m "images_extracted" -o "images_aligned"
```

b) Directories will be searched for and created in the current working directory. Include the path to specify other directories:

```bash
traitor align -i "Projects/proj_X/images" -m "Projects/proj_X/images_extracted" -o "Projects/proj_X/images_aligned"
```

### 3. Measure

```bash
Calculate measurements for multiple image-mask pairs.

Required options:
  -i, --input_dir DIRECTORY  Directory containing the outputs of the "traitor
                             align" command.  [required]
  -o, --out_file FILE        Output (CSV) file. By default a file with the name
                             "<INPUT_DIR>_measurements.csv" will be created in
                             the current working directory
                             (/Users/tankred/python_projects/traitor).

Color options:
  -n, --n_colors INTEGER     Number of dominant colors to extract. The specified
                             value should be power of two.  [default: 4]

Other options:
  -t, --n_proc INTEGER       Number of parallel processes to run. Should not be
                             set higher than the number of CPU cores.  [default:
                             1]
  -h, --help                 Show this message and exit.
```

#### Examples (enter code in your CLI):

a) Run code with minimal requirements. This creates the file ‘images_aligned_measurements.csv’ in the current working directory:

```bash
traitor measure -i "images_aligned"
```

b) Directories will be searched for and created in the current working directory. Include the path to specify other directories:

```bash
traitor measure -i "Projects/proj_X/images_aligned" -o "Projects/proj_X/objects_measurements.csv"
```

c) Specify output of 8 dominant colours:

```bash
traitor measure -i "images_aligned" -n 8
```

#### Output CSV schema

The CSV produced by `measure` has one row per detected object, with these column groups, in order:

| Group | Columns | Description |
|-------|---------|--------------|
| Metadata | `image_name`, `image_file`, `mask_file`, `group` | Identifiers for the source image, mask and align-output subdirectory the object came from. |
| Shape | `length`, `width`, `aspect_ratio`, `area`, `perimeter`, `surface_structure`, `solidity`, `circularity` | Morphometric traits computed from the object's mask and convex hull. |
| Colour | `R_median`, `G_median`, `B_median`, `R_mean`, `G_mean`, `B_mean`, `sR_median`, `sG_median`, `sB_median`, `sR_mean`, `sG_mean`, `sB_mean`, `rgb_N_*` | Median/mean colour (gamma-corrected RGB and raw sRGB) plus `N` dominant colours (`rgb_0_r`, `rgb_0_g`, `rgb_0_b`, `rgb_0_frac`, ...) obtained via median-cut quantisation (`-n`/`--n_colors`). |
| Contour | `x_0, y_0, x_1, y_1, ..., x_49, y_49` | The object's 50-vertex resampled contour (`DEFAULT_N_CONTOUR_VERTICES` in `traitor/defaults.py`), always the **last 100 columns** of the file. |

The `shape` command reads the contour columns **by position** (the last `N * 2` columns), not by name. If you add or reorder columns upstream of the contour block, `shape` will silently read the wrong data. See [docs/adr/0002-csv-schema-by-name.md](docs/adr/0002-csv-schema-by-name.md) for the proposed fix (a name-based schema).

### 4. Shape (experimental)

```bash
<EXPERIMENTAL> Calculate shape clusters.

Required options:
  -i, --measurements_file FILE  Input measurements (CSV) file as produced by
                                the measure command.  [required]
  -o, --out_dir DIRECTORY       Output directory. Will be created if it does
                                not exist. By default a directory with the
                                name "<MEASUREMENTS_FILE_NAME>_shape" will be
                                created in the current working directory
                                (/Users/tankred/python_projects/traitor).

Clustering options:
  -k, --n_clusters INTEGER RANGE   Number of shape clusters.  [default: 5;
                                   x>=2]
  -d, --descriptors INTEGER RANGE  Number of Fourier descriptors to use for
                                   shape approximation.  [default: 10; x>=1]
  -p, --n_pcs INTEGER RANGE        Number of principal coordinates of the
                                   Fourier descriptors to retain for
                                   clustering.  [default: 5; x>=1]

Other options:
  -h, --help  Show this message and exit.
```

`shape` groups objects by outline shape: it fits elliptic Fourier descriptors to each object's contour, reduces them with PCA, and clusters the result with K-Means. It is marked `<EXPERIMENTAL>` because its contract with `measure`'s output is positional, not by column name (see the note above and ADR-0002).

#### Example (enter code in your CLI):

```bash
traitor shape -i "images_aligned_measurements.csv" -o "shape_clusters" -k 4
```

This writes five files to the output directory:

- `pca.pkl`, `km.pkl` — the fitted PCA and K-Means models (Python pickles).
- `coeffs.csv` — elliptic Fourier coefficients per object.
- `pcs.csv` — principal components per object.
- `cl.csv` — cluster assignment per object.

**Security note:** `pca.pkl` and `km.pkl` are Python pickles. Deserialising a pickle can execute arbitrary code, so only ever load one you produced yourself — never a `.pkl` received from an untrusted or third-party source. See [docs/adr/0002-csv-schema-by-name.md](docs/adr/0002-csv-schema-by-name.md) for the related discussion on `shape`'s input contract.

## Example analysis

In the following, we will explore how Traitor can be applied to automatically extract traits from biological objects.

### 1. Download the data:

The test image dataset (containing four images) is available as ‘sample_images.zip’ at https://doi.org/10.6084/m9.figshare.21206507.

#### Download and unzip from the CLI:

Windows:

```powershell
wget https://figshare.com/ndownloader/files/38302869 -O "sample_images.zip"
mkdir traitor_test
Expand-Archive -Path "sample_images.zip" -DestinationPath "traitor_test"
```

Mac:

```bash
wget https://figshare.com/ndownloader/files/38302869 -O "sample_images.zip"
mkdir traitor_test
unzip sample_images.zip -d "traitor_test"
```

### 2. Extract contours

Extract contours, creating a mask (for align command), contour output to assess the quality of image segmentation, and bounding boxes for every object detected object:

```bash
traitor extract -i "traitor_test" -o "traitor_test_extracted" -u -b
```

The output will look similar to this (image was rotated to improve visualisation):

- **Mask**: ![Mask](./images/mask.png)
- **Contour output**: ![Contours](./images/contours.jpg)
  - Detail of **contour output** showing yellow outline around objects: ![Contours](./images/contours_detail.jpg)
- **Bounding boxes** placed in a subdirectory (only 4 are shown here):<br>
  ![Bounding Box 1](./images/bb1.png)
  ![Bounding Box 2](./images/bb2.png)
  ![Bounding Box 3](./images/bb3.jpg)
  ![Bounding Box 4](./images/bb4.jpg)

### 3. Align contours

Align contours and extract rotated contours from images

```bash
traitor align -i "traitor_test" -m "traitor_test_extracted" -o "traitor_test_aligned"
```

The output will be placed in 3 folders:

- **Contours**: CSV file with contour coordinates
- **Extractions**: rotated images (only 4 are shown here)<br>
  ![Extraction 1](./images/ex1.jpg)
  ![Extraction 2](./images/ex2.jpg)
  ![Extraction 3](./images/ex3.jpg)
  ![Extraction 4](./images/ex4.jpg)
- **Masks**: rotated masks (only 4 are shown here)<br>
  ![Mask 1](./images/m1.png)
  ![Mask 2](./images/m2.png)
  ![Mask 3](./images/m3.png)
  ![Mask 4](./images/m4.png)

### 4. Extracts measurements

```bash
traitor measure -i "traitor_test_aligned" -o "traitor_test_measurements.csv"
```

This will write a CSV file with all extracted measurements to `traitor_test_measurements.csv` (see [output schema](#output-csv-schema) above).

## Dependencies

Runtime dependencies (see `pyproject.toml` for exact version constraints):

- [scikit-image](https://scikit-image.org/) — image segmentation, morphology, region properties.
- [scikit-learn](https://scikit-learn.org/) — K-Means clustering, PCA.
- [opencv-python](https://github.com/opencv/opencv-python) — contour detection, image I/O.
- [numpy](https://numpy.org/) — array operations.
- [pandas](https://pandas.pydata.org/) — CSV I/O and tabular data.
- [scipy](https://scipy.org/) — Procrustes alignment, geometric median.
- [pillow](https://python-pillow.org/) — image format support (transitive, pinned directly for security).
- [cloup](https://cloup.readthedocs.io/) — CLI option groups on top of Click.
- [tqdm](https://tqdm.github.io/) — progress bars.
- [pyefd](https://github.com/hbldh/pyefd) — elliptic Fourier descriptors.
- [matplotlib](https://matplotlib.org/) — shape cluster visualisation (`shape` command).
- [fonttools](https://github.com/fonttools/fonttools) — transitive dependency of matplotlib, pinned directly for security.

## Project documentation

- [docs/adr/](docs/adr/) — architecture decision records (proposed refactors, pipeline layout, CSV schema, module decomposition).
- [docs/testing-strategy.md](docs/testing-strategy.md) — current test coverage, risk matrix against the ADRs, and known gaps.

## License

MIT License. Copyright (c) 2022 Tankred Ott. See [LICENSE](LICENSE) for the full text.
