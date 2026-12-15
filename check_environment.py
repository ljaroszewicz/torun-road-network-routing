import sys
import arcpy

print("Python:", sys.executable)
print("ArcGIS Pro:", arcpy.GetInstallInfo()["Version"])
print("Licencja:", arcpy.ProductInfo())
print("OK — ArcPy działa w PyCharmie")