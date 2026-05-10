import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')

import django
django.setup()

import traceback
from logs.utils import parse_las_format

file_path = r'c:\Users\abhay dwivedi\Desktop\copy_project\Titanichthys_1_logs_depth - Copy.las'
print(f'Testing file: {file_path}')

try:
    result = parse_las_format(file_path)
    if result is not None:
        print(f'Success! Shape: {result.shape}')
        print(f'Columns: {list(result.columns)[:10]}')
    else:
        print('Parser returned None')
except Exception as e:
    print(f'Error: {str(e)}')
    traceback.print_exc()
