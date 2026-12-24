# ADR 0008: D8 Channels: every channel calls the same commands

Status: accepted, 2026-12-24

## Context

36% of Kenyan devices are feature phones and 35% of individuals use the internet.

## Decision

Web, Android app, SMS, USSD and locker keypad are thin adapters over one set of command handlers. A printed manifest is the last resort. WhatsApp is a later adapter.

## Consequences

USSD flows are limited to three steps. Anything a feature-phone user cannot do is listed with its alternative.

## What would make us revisit

Sellers or recipients overwhelmingly asking for WhatsApp.
