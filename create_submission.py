import os
import zipfile
import hashlib
import datetime

# Files to exclude from zip
EXCLUDE = [
    '__pycache__',
    '.pytest_cache',
    '*.pyc',
    '.venv',
    '.env',
    '.git',
    '*.db'
]

def should_include(path):
    for pattern in EXCLUDE:
        if pattern in path:
            return False
    return True

def create_submission_zip():
    # Get current timestamp
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    zip_name = f'vehicle_parking_app_submission_{timestamp}.zip'
    
    # Create zip file
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk('.'):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if should_include(d)]
            
            for file in files:
                if should_include(file):
                    filepath = os.path.join(root, file)
                    arcname = os.path.relpath(filepath, '.')
                    zf.write(filepath, arcname)
    
    # Calculate MD5 hash
    md5_hash = hashlib.md5()
    with open(zip_name, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            md5_hash.update(chunk)
    
    print(f'\nSubmission package created: {zip_name}')
    print(f'MD5 checksum: {md5_hash.hexdigest()}')
    print('\nSubmission package contents:')
    with zipfile.ZipFile(zip_name, 'r') as zf:
        for info in zf.infolist():
            print(f'- {info.filename}')

if __name__ == '__main__':
    create_submission_zip()