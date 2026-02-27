import requests
from datetime import datetime, timezone, timedelta

API_URL = "http://localhost:8000"

jobs_data = [
    {"title": "Backend Engineer", "company": "TechNova"},
    {"title": "Python Developer", "company": "DataSphere"},
]

def seed_database():
    print("Seeding database...")
    for job in jobs_data:
        response = requests.post(f"{API_URL}/jobs/", json=job)
        if response.status_code == 200:
            job_id = response.json()["id"]
            print(f"Created Job: {job['title']} at {job['company']} (ID: {job_id})")

            applied_event = {
                "status": "applied",
                "notes": "Applied via company website",
                "timestamp": (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
            }
            requests.post(f"{API_URL}/jobs/{job_id}/events/", json=applied_event)
            print(f"  -> Added 'applied' event.")

            if job["company"] == "TechNova":
                interview_event = {
                    "status": "interview",
                    "notes": "First round technical screen",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
                requests.post(f"{API_URL}/jobs/{job_id}/events/", json=interview_event)
                print(f"  -> Added 'interview' event.")
        else:
            print(f"Failed to create job {job['title']}: {response.text}")

if __name__ == "__main__":
    seed_database()
    print("Done!")