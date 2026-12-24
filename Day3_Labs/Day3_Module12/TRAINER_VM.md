# Lab 26 | Trainer rehearsal and GCP VM demonstration

Run the Docker rehearsal before class. The local Python path was exercised separately. Building and starting the actual image requires Docker Engine. Use a dedicated Ubuntu 24.04 VM with outbound access to the package registries. A suggested starting point is 2 vCPUs, 4 GB RAM and a 25 GB disk. Use the trainer account only. Keep TCP 8000 closed to public access.

## Prepare before class

1. Use an approved existing VM or create a disposable VM. Ensure SSH access and outbound internet. Use IAP when configured for the account, VM and firewall. A VM without a public IP still needs egress for downloads.
2. Install Docker Engine using the official Ubuntu instructions at https://docs.docker.com/engine/install/ubuntu/ if necessary. Install python3, curl and unzip if missing. Confirm the daemon and test image work.

```bash
sudo docker version
sudo docker run --rm hello-world
python3 --version
```

3. Transfer the pristine Day3_Labs.zip only. Use the SSH browser upload control or run the following on a laptop with authenticated gcloud. Substitute VM_NAME, PROJECT_ID and ZONE. For an IAP-only VM include --tunnel-through-iap on the gcloud commands.

```bash
gcloud compute scp Day3_Labs.zip VM_NAME:~/ --project PROJECT_ID --zone ZONE
gcloud compute ssh VM_NAME --project PROJECT_ID --zone ZONE
```

4. On the VM use a fresh directory. Run the rehearsal script or the equivalent manual sequence below. Choose one path per container.

```bash
unzip Day3_Labs.zip
cd Day3_Labs/Day3_Module11
bash vm_demo.sh
```

The script builds the image, starts a loopback-only container and runs the HTTP checks inside it. It leaves the service running for review. For a fresh live demonstration after rehearsal, remove that demo container once its results are no longer needed. Keeping the image makes the next build faster.

## Manual classroom path

Inside the extracted VM directory with no existing ops-module11 container, run each command and inspect the result.

```bash
python3 15_setup.py
sudo docker build -t ops-assistant:1.0 .
sudo docker run -d --name ops-module11 --env-file lab.env -e LAB_ENV=vm-demo -p 127.0.0.1:8000:8000 ops-assistant:1.0
sudo docker ps
sudo docker logs --tail 15 ops-module11
```

Wait for application startup. Run the checks.

```bash
curl -fsS http://127.0.0.1:8000/health
sudo docker exec ops-module11 python 16_check_api.py
sudo docker logs --tail 15 ops-module11
sudo docker stats --no-stream ops-module11
```

The VM uses a different lab.env. Never copy a trainee key into the image or display keys in a shared terminal. The checker runs inside the container using runtime variables.

## Optional laptop browser

For an OpenSSH-based gcloud setup, run this in a second laptop terminal and keep it open. Add --tunnel-through-iap before the standalone -- if appropriate.

```bash
gcloud compute ssh VM_NAME --project PROJECT_ID --zone ZONE -- -N -L 127.0.0.1:18000:127.0.0.1:8000
```

Visit http://127.0.0.1:18000/health and confirm vm-demo. Open http://127.0.0.1:18000/docs. If the client uses another SSH implementation, use the VM-local curl and docker exec demonstration. No inbound rule on port 8000 is required.

## Cleanup

The classroom container has no persistent volume. Removing it removes its local database and traces. Review any required evidence first. End the tunnel with Ctrl+C. Remove only the demo container and optionally its image.

```bash
sudo docker stop ops-module11
sudo docker rm ops-module11
sudo docker image rm ops-assistant:1.0
```

Stop or retire the dedicated VM and review retained disks and other chargeable resources. Keep production data out of this exercise.
