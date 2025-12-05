import os
import subprocess
import time

COMPOSE_CMD = "docker compose up -d --scale worker=4"

def run_command(cmd):
    print(f"\n▶ Running: {cmd}")
    process = subprocess.Popen(cmd, shell=True)
    process.communicate()

def check_containers():
    print("\n▶ Checking running containers...")
    os.system("docker compose ps")

def main():
    print("\n🚀 Starting Tender Extraction Pipeline...\n")

    # Step 1 — start the docker system
    run_command(COMPOSE_CMD)

    # Step 2 — wait for containers to initialize
    print("\n⏳ Waiting for services to start...\n")
    time.sleep(3)

    # Step 3 — show container status
    check_containers()

    print("\n✅ Pipeline is now LIVE.")
    print("   Scheduler + Redis + Workers are running.")
    print("   You can now check logs using:")
    print("   → docker compose logs -f scheduler worker\n")

if __name__ == "__main__":
    main()
