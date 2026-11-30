import os
import ee
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv("EE_PROJECT_ID")

if not project_id:
    raise ValueError("EE_PROJECT_ID missing from .env")

ee.Authenticate()
ee.Initialize(project=project_id)

print("Google Earth Engine authentication successful!")
print(ee.String("Hello from Earth Engine!").getInfo())