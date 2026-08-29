# Aster CLI

Command-line interface for the Aster star enhancement engine. Processes FITS images without requiring Siril, PyQt6, or a display server.

## Requirements

```
pip install numpy scipy astropy
```

PyQt6 and sirilpy are **not** required — the CLI mocks them at import time and uses only the processing functions from the main Aster script.

## Usage

Run from the repository root:

```bash
python cli/aster_cli.py <input.fits> -o <output.fits> [options]
```

At least one effect must be enabled: `--glow` and/or `--spikes`.

## Quick start

```bash
# Subtle glow only
python cli/aster_cli.py stars.fits -o enhanced.fits --glow

# Glow + spikes
python cli/aster_cli.py stars.fits -o enhanced.fits \
    --glow --glow-radius 10 --glow-strength 0.45 \
    --spikes --spike-length 300

# Linear star layer (from StarNet, unstretched)
python cli/aster_cli.py stars.fits -o enhanced.fits --linear --logd 9 \
    --glow --spikes --spike-length 300 --spike-strength 1.5

# JWST-style spikes with spectral diffraction
python cli/aster_cli.py stars.fits -o enhanced.fits \
    --spikes --spike-type JWST --spike-length 500 --spectral

# Full works: glow, spikes, secondary spikes, spectral
python cli/aster_cli.py stars.fits -o enhanced.fits --overwrite \
    --glow --glow-radius 10 --glow-strength 0.45 \
    --spikes --spike-length 300 --spectral \
    --secondary --secondary-length 80 --secondary-strength 0.40
```

On Windows PowerShell, put the entire command on one line (no `\` continuation).

## Options reference

### General

| Option | Description |
|---|---|
| `input` | Input stars-only FITS file (positional argument) |
| `-o`, `--output` | Output FITS file path (required) |
| `--overwrite` | Overwrite output file if it already exists |

### Input mode

| Option | Default | Description |
|---|---|---|
| `--linear` | off | Treat the input as linear (unstretched) data. Applies a temporary Rational LogD stretch for processing, then reverses it before writing the output. Use this when your star layer comes directly from star/starless separation (e.g. StarNet) before any histogram stretch. |
| `--logd` | `9.0` | Rational LogD stretch intensity (1.0-21.0). Higher values stretch fainter stars more aggressively. Only used with `--linear`. |

### Star detection

Controls which pixels are identified as stars. These affect detection only and never modify the output pixel values.

| Option | Default | Description |
|---|---|---|
| `--detection-black` | `0.20` | Black point clip (0.0-0.99). Raises the floor to exclude faint background noise from detection. Increase if noisy pixels are being falsely detected as stars. |
| `--detection-white` | `0.90` | White point (0.01-1.0). Controls how quickly surviving star cores rise above the detection threshold. Lower values are more selective. |

### Glow

Adds a soft luminous halo around detected stars using Screen blending (non-linear) or additive blending (linear).

| Option | Default | Description |
|---|---|---|
| `--glow` | off | Enable the glow effect. |
| `--glow-blur` | `Moffat` | Blur kernel shape. Choices: `Gaussian`, `Multi-scale Gaussian`, `Moffat`, `Triangle`, `Box`, `Disk`. Moffat produces the most photographic halo with realistic PSF-shaped wings. |
| `--glow-radius` | `10.0` | Blur radius in pixels. Larger values spread the halo further from each star. |
| `--glow-diameter` | `15.0` | Minimum star diameter in pixels. Stars smaller than this are excluded from the glow. Use to skip hot pixels and noise while catching real stars. |
| `--glow-feather` | `20.0` | Diameter cutoff feather in pixels. Stars near the diameter threshold fade in smoothly over this range rather than switching abruptly. |
| `--glow-strength` | `0.50` | Glow intensity (0.0-2.0). Values above 0.7 start looking artificial. |
| `--glow-gamma` | `0.70` | Glow gamma (0.1-3.0). Below 0.5 spreads the halo broadly; above 1.0 tightens it close to the star core. |
| `--glow-blend` | `100` | Blend percentage (1-100). Mixes the glow result with the original at this ratio. |

### Spikes

Adds crisp diffraction spikes rendered from point emitters at each detected star centre.

| Option | Default | Description |
|---|---|---|
| `--spikes` | off | Enable diffraction spikes. |
| `--spike-type` | `Newtonian` | Spike pattern. `Newtonian` produces four spikes at 90-degree intervals. `JWST` produces six long mirror spikes at 60-degree intervals plus two shorter strut spikes. |
| `--spike-diameter` | `20.0` | Minimum star diameter for spikes in pixels. Independent of the glow diameter setting. |
| `--spike-feather` | `30.0` | Diameter cutoff feather for spikes in pixels. |
| `--spike-strength` | `0.80` / `1.50` | Spike intensity (0.0-2.0). Defaults to 0.80 for non-linear input, 1.50 for linear (additive blending needs higher values to be visible). |
| `--spike-length` | `400.0` | Maximum spike length in pixels for the brightest star. Smaller stars scale proportionally. Scale to your image resolution. |
| `--spike-width` | `1.0` | Optical line width in pixels applied via Gaussian blur. Keeps spikes crisp at low values; above 3 looks soft. Independent of star size. |
| `--spike-angle` | `0.0` | Rotation angle in degrees (0-45). Rotates the entire spike pattern. |
| `--spike-blend` | `100` | Blend percentage (1-100). Also applies to secondary spikes. |

### Spectral diffraction

Adds a rainbow-like spectral dispersion along each spike arm, simulating chromatic diffraction. Only applies when spikes are enabled.

| Option | Default | Description |
|---|---|---|
| `--spectral` | off | Enable spectral diffraction. |
| `--spectral-strength` | `100` | Spectral intensity as a percentage (0-100). |
| `--spectral-saturation` | `150` | Colour saturation as a percentage (0-200). Values above 100 produce more vivid rainbow colours. |

### Secondary spikes (Newtonian only)

Adds shorter, softer secondary spikes offset 45 degrees from the primary Newtonian spikes. Ignored when spike type is JWST. Requires `--spikes` to be enabled.

| Option | Default | Description |
|---|---|---|
| `--secondary` | off | Enable secondary spikes. |
| `--secondary-diameter` | `20.0` | Minimum star diameter for secondary spikes in pixels. |
| `--secondary-feather` | `10.0` | Diameter cutoff feather in pixels. |
| `--secondary-strength` | `0.40` | Secondary spike intensity (0.0-2.0). |
| `--secondary-length` | `80.0` | Secondary spike length in pixels. |
| `--secondary-width` | `4.0` | Secondary spike line width in pixels. Wider than primary spikes for a softer look. |

## How it works

1. Reads a stars-only FITS image (the output of star/starless separation).
2. Normalizes pixel values to 0-1 float32 working range.
3. In linear mode, applies a temporary Rational LogD stretch so the established Aster effects work on visible data.
4. Runs star detection to build a catalog of star positions, diameters, and brightnesses.
5. Applies enabled effects (glow, spikes, secondary spikes) using Screen blending (non-linear) or additive blending (linear).
6. In linear mode, reverses the LogD stretch so the output stays in linear space.
7. Writes the result as FITS with processing history in the header.

The output is a stars-only layer with enhanced cosmetics. Recombine it with your starless layer in your preferred editor (Siril, PixInsight, Photoshop) using Screen blending.

## FITS header

The CLI writes `HISTORY` entries to the output FITS header recording which effects were applied and their parameters, so processing is traceable.
