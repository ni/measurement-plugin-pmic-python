## Build EXE for each measurement

#### [GitHub explanation](https://github.com/ni/measurementlink-python?tab=readme-ov-file#create-executable-for-python-scripts)

1. Set up the plug-in environment as described in [software development](sw-dev.md#setup-by-instrumentstudio-version), then install [PyInstaller](https://pyinstaller.org/en/stable/) in that environment. For a 26.0 Poetry project, first confirm that `poetry env info --path` points to the plug-in's `.venv`, then run these commands from the plug-in directory:

   ```bat
   poetry run python -m ensurepip --upgrade
   poetry run python -m pip install pyinstaller
   ```

   PyInstaller is a build-only tool and is not included in the Poetry lock file. For a 24.0 plug-in, install it with `pip install -U pyinstaller` in its activated environment.

2. From the plug-in directory, run the following for a 26.0 project:

   ```bat
   poetry run python -m PyInstaller --onefile --console --paths .venv\Lib\site-packages measurement.py
   ```

   For a 24.0 plug-in, use `pyinstaller --onefile --console --paths .venv\Lib\site-packages measurement.py` in its activated environment.

   ![alt text](images/build-exe.png)

3. After successful execution of command build and dist folders will be formed in working directory

   ![alt text](images/build-dist-folders.png)

4. measurement.exe will be present in dist folder.

   ![alt text](images/dist.png)

5. Add service-config and UI files in dist folder and change folder and exe name accordingly.

   ![alt text](images/dist-folder.png)

6. change path to exe file name in service-config file

   ![alt text](images/service-config-change.png)


Note: Please note that the /build and /dist folder must not be committed to repo and will be ignored by .gitignore upon commit.

## Build NIPKG for the plugin

1. Open the NIPM package build spec under /package folder
    
    ![alt text](images/package-folder.png)

2. Select the Package listed under 'Packages' tab. Ensure the version and other configurations are updated under 'Properties' tab.
    
    ![alt text](images/nipb-package-properties.png)

3. When using LabVIEW UI for the measurements, ensure LabVIEW Run Time Engine is added as a dependency. If not, add it by right clicking on package name and selecting 'Add Dependencies'.
    
    ![alt text](images/add-dependencies.png)

4. In the Inputs tab, ensure the 'builds' folder is loaded with all measurement EXEs. 

    ![alt text](images/nipb-inputs-tab.png)

5. Ensure the destination for the package installation is set to the below location:
    "C:\ProgramData\National Instruments\MeasurementLink\Services"

    ![alt text](images/nipb-destinations.png)

6. Click on 'Build Solution' icon.

    ![alt text](images/nipb-build-solution.png)

7. Once the build process is complete, you should be able to see a new version of package created in Package folder parallel to build spec.
    
    **Package Folder:**
   
    ![alt text](images/built-package.png)

    **Package File:**
   
    ![alt text](images/nipm-package-file.png)


Note: Please note that the built NIPM packages must not be committed to repo. The folders created upon building NI PKG (Packages, ProcessingStage) will be ignored by .gitignore upon commit.

## Create and Update NIPM Feeds
1. The NIPM packages for different measurement plugins are added to an NIPM feed. So the users can install new packages or receive updates on existing feeds by subscribing to the feed.

2. The feeds for Measurement plugins are maintained under the below repo.
https://github.com/NI-MeasurementLink-Plug-Ins/package-manager-feeds

3. Please follow the procedure mentioned in below document for adding new packages or updating new versions of existing packages to the feed.
https://github.com/NI-MeasurementLink-Plug-Ins/package-manager-feeds/blob/main/package-feed-updater/README.md