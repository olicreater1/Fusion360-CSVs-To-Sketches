"""Import 3D propeller sections from CSV files (x, y, z) and loft using 3D curves."""

import traceback
import adsk.core
import adsk.fusion
import csv
import os

def run(_context: str):
    ui = None
    try:
        app = adsk.core.Application.get() # all the hooks
        ui  = app.userInterface
        design = app.activeProduct
        root = design.rootComponent

        # folder thingy
        folderDlg = ui.createFolderDialog()
        folderDlg.title = 'Select folder containing 3D section CSV files'
        if folderDlg.showDialog() != adsk.core.DialogResults.DialogOK:
            return

        folder = folderDlg.folder

        # read all CSV
        files = [f for f in os.listdir(folder) if f.lower().endswith('.csv')]
        files.sort()

        if not files:
            ui.messageBox('No CSV files found in the selected folder.')
            return

        # sketch time >:3
        sketch = root.sketches.add(root.xYConstructionPlane)

        splines = []

        # read all the points
        for fname in files:
            path = os.path.join(folder, fname)

            raw_pts = []
            with open(path, 'r') as f:
                reader = csv.reader(f)
                for row in reader:
                    if len(row) >= 3:
                        try:
                            x = float(row[0])
                            y = float(row[1])
                            z = float(row[2])
                            raw_pts.append((x, y, z))
                        except:
                            pass

            if len(raw_pts) < 3:
                ui.messageBox(f'File {fname} has less than 3 valid points, skipping.')
                continue

            # collects points :O
            pointCollection = adsk.core.ObjectCollection.create()
            for x, y, z in raw_pts:
                pointCollection.add(adsk.core.Point3D.create(x, y, z))

            # yo its spline... BUT 3D ?!
            try:
                spline = sketch.sketchCurves.sketchFittedSplines.add(pointCollection)
                # PLEASE CLOSE SPLINE COME ON FUSION I BEG
                try:
                    spline.isClosed = True
                except:
                    start_pt = spline.fitPoints.item(0)
                    end_pt = spline.fitPoints.item(spline.fitPoints.count - 1)
                    sketch.sketchCurves.sketchLines.addByTwoPoints(start_pt, end_pt)
                splines.append(spline)
            except:
                ui.messageBox(f'Failed to create spline for {fname}.\n{traceback.format_exc()}')
                continue
            
        # try loft, doesn't even work sometimes
        if len(splines) < 2:
            ui.messageBox("Not enough sections to loft.")
            return

        # loft BUT 3D :0 ?!
        loftFeats = root.features.loftFeatures
        loftInput = loftFeats.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)

        goodSplines = []

        for spline, fname in zip(splines, files):
            try:
                testInput = loftFeats.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
                testInput.loftSections.add(spline)
                loftFeats.add(testInput)  # test loft
                goodSplines.append(spline)
            except:
                ui.messageBox(f"Skipping {fname}: self-intersecting or invalid.")
                continue

        # now loft the good sketches (PLEASE)
        finalInput = loftFeats.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        for s in goodSplines:
            finalInput.loftSections.add(s)

        loft = loftFeats.add(finalInput)


        ui.messageBox("3D loft complete. You can now export STL/STEP from Fusion.")

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
