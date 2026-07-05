# Arcane

Modern Docker & Swarm management UI — a clean alternative/companion to Portainer.

## Overview

This stack runs the Arcane **manager**, which manages your **local Docker host**
through the Docker socket:

- persistent application data (users, settings, registered environments)
- Docker socket access for local container/stack management
- optional Traefik labels
- optional Diun/Tugtainer update label
- reusable shared networking

If the socket belongs to a **Swarm manager**, the same "Local Docker" environment
also exposes the whole Swarm workspace (services, stacks, nodes, configs, secrets).
Arcane **protects** this local environment — it cannot be deleted from the UI or API.

## Setup

1. Copy the variables from `.env.example` into the central `../../../.env`.
2. Generate the two secrets (never commit real values):
   ```bash
   openssl rand -hex 32   # ARCANE_ENCRYPTION_KEY
   openssl rand -hex 32   # ARCANE_JWT_SECRET
   ```
3. `docker compose up -d`
4. Open `http://<host>:3552` (or your Traefik domain) and create the first admin user.

## Multi-host (edge agents)

For extra hosts, deploy Arcane's **headless agent** (`ghcr.io/getarcaneapp/arcane-headless`)
on each node in **edge mode** (`EDGE_AGENT=true`), pointing `MANAGER_API_URL` at this
manager and using a per-node `AGENT_TOKEN` generated in the UI (*Environments → Deploy Agent*).
Each token is bound to one node — a token used on the wrong node reports a **mismatch**.
There is no agent for the manager's own host: its local environment already covers it.

> Tip: Arcane's **Projects** tab is Docker **Compose only**. Point `PROJECTS_DIRECTORY`
> at a compose tree — never at Swarm stack files (they'd show as "stopped" since they
> run as swarm *services*; manage those in the Swarm workspace).

## Networks

- `shared` → general cross-stack communication (also used by edge agents)
- `proxy` → reverse proxy exposure

## References

- Docs: https://getarcane.app/docs
- Image: `ghcr.io/getarcaneapp/manager`
