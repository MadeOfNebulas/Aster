# Aster

**Star Cosmetic Enhancement for Siril**  
**Version 1.3.0 — Star Glow · Star Spikes**

Created by Panagiotis Stefos ©

Aster is an interactive Python script for [Siril](https://siril.org/) designed to enhance stars-only images with customizable star glow and diffraction spikes. It supports both stretched and linear star masks while providing a live preview of the result.

## Main features

- Non-linear (stretched) and linear (unstretched) star-mask support
- Multiple star-glow blur profiles
- Newtonian and JWST-style diffraction spikes
- Primary and optional secondary soft spikes
- Optional spectral diffraction colour
- Adjustable star selection with diameter cutoff and feathering
- Separate strength, length, width, angle and blend controls
- Exclusion-mask lasso for protecting selected image areas
- Optional starless-background preview
- Adjustable preview resolution, zoom and panning
- Before/after comparison by holding the Space bar
- Full-resolution processing when the result is pushed to Siril

## How it works

Aster reads the stars-only image currently open in Siril and detects stars using adjustable black-point and white-point detection levels. The same detection data is shared by the glow and spike tools.

The **Minimum Star Diameter** control determines which stars receive an effect. **Cutoff Feather** creates a gradual transition around that threshold, preventing smaller stars from being removed abruptly from the selection.

The preview can be displayed at a reduced resolution for faster adjustments. Final processing is always calculated again from the full-resolution image when **Push result to Siril** is pressed.

### Non-Linear mode

Use **Non-Linear (Stretched)** when the stars-only image has already been stretched. Aster applies the selected glow and spike effects directly to the stretched data using its established Screen-compositing workflow.

### Linear mode

Use **Linear (Unstretched)** when working with an unstretched stars-only image.

Aster temporarily applies a Rational LogD stretch for preview and processing, uses the same familiar glow and spike controls, and then reverses the LogD transformation before returning the result to Siril. The pushed star mask therefore remains linear and can be stretched later during star recomposition.

Linear diffraction spikes use a strong inner section and a progressively weaker outer tail. With a mild later stretch, only the brighter inner portion is visible. Increasing the stretch gradually reveals more of the spike length.

## Starless background preview

The **Load Starless Image** button can load a processed FITS or TIFF starless image and display it beneath the stars. This makes it easier to judge glow, spike strength and spectral colour in the context of the finished image.

The starless image is used **only for preview**. It does not affect star detection, is not processed by Aster and is not included in the image pushed back to Siril.

The starless image must have the same width and height as the stars-only image.

## Exclusion mask

Use **Draw exclusion lasso** to outline regions that should be protected from the effects. The mask can be applied independently to star glow and star spikes. Its visibility can be toggled without disabling the mask itself.

## Installation

1. Download `Aster_v1.3.0.py`.
2. Place it in a folder used for Siril Python scripts.
3. In Siril, open **Preferences → Scripts** and add that folder to the script search paths if necessary.
4. Apply the changes or restart Siril.
5. Open a stars-only image and launch Aster from Siril's Scripts menu.

Aster is designed for Siril 1.4 or newer. On first launch, Siril may need to install the required Python packages in its own environment.

## Basic workflow

1. Open a stars-only FITS or TIFF image in Siril.
2. Select **Non-Linear (Stretched)** or **Linear (Unstretched)**.
3. Optionally load the corresponding processed starless image for preview.
4. Enable Star Glow, Star Spikes or both.
5. Adjust the controls while watching the live preview.
6. Hold the Space bar to compare the processed and original star layers.
7. Press **Push result to Siril** when satisfied.
8. Continue processing or save the result from Siril.

## Important notes

- Aster expects a **stars-only image**, not a complete astrophotography image.
- Select the correct input mode before adjusting the effects.
- Preview resolution affects interface performance but not the full-resolution result.
- The original image can be restored using Siril's Undo command after pushing a result.
- Results depend on the stretch, star size, image scale and characteristics of the source data, so the default settings are intended as a starting point.

## License

Aster is released under the **GNU General Public License v3.0 or later**.

