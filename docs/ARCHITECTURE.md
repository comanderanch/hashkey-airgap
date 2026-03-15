# Hashkey Air Gap — Flash Drive Protocol
## Separate build from hashkey-standalone
## No network dependency
## No MAC registry (network style)
## Drive IS the authorization
## Two authorized machines per drive default
## Crossover capable via hashkey-bridge

This build handles:
— Physical flash drive transfers
— Air gapped machine data delivery
— Drive authorized compiler install
— Fold update without new drive
— Multi machine drive authorization

This build does NOT handle:
— Network transmission
— Worker service execution
— Remote VPS deployment
— Persistent network MAC registry
Those live in hashkey-standalone only.

Crossover to network protocol handled
by hashkey-bridge — separate build.
