import os
from google.cloud import storage

class CloudConfig:
    def __init__(self):
        self.bucket_name = os.getenv('GCS_BUCKET_NAME', 'travel-ai-csv-data-YOUR_PROJECT_ID')
        self.client = storage.Client()
        
    def download_csvs(self, local_dir='data/user_csvs'):
        """Download CSV files from Cloud Storage to local directory."""
        os.makedirs(local_dir, exist_ok=True)
        bucket = self.client.bucket(self.bucket_name)
        
        for blob in bucket.list_blobs(prefix='user_csvs/'):
            if blob.name.endswith('.csv'):
                local_path = os.path.join(local_dir, os.path.basename(blob.name))
                blob.download_to_filename(local_path)
                print(f"Downloaded {blob.name} to {local_path}")

cloud_config = CloudConfig()