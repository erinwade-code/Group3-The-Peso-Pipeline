# The Peso Pipeline: USD/PHP Exchange Rate Analysis
DSA2 Programming for Data Science, Group 3

## Members
Member 1: Neo Carl Jacinto
Member 2: Erin Wade A. Acuna
Member 3: Lance Wesley Santos
Member 4: John Oswald Amon
Member 5: Gabriel Dolar

## Python version
3.x.x

## Setup
git clone <repo URL>
cd group3-peso-pipeline
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

## Problem and questions
1. How has the BSP USD/PHP exchange rate changed from 2019 to 2026, and how do its average monthly changes differ by calendar month
2. How do monthly changes in the peso rate relate to Philippines' inflation rate, and at what lag is the relationship strongest?
3. How does 30-day rolling peso volatility behave in the 30 days after geopolitical events compared with periods without events

## Repository 
URL: https://github.com/erinwade-code/Group3-The-Peso-Pipeline

## Data access
Raw files are in data/raw/ (BSP daily and monthly exchange rates, PSA inflation, events timeline).
Sources, access dates and limitations: docs/data_sources.md.

## Setup
git clone https://github.com/erinwade-code/Group3-The-Peso-Pipeline.git
cd Group3-The-Peso-Pipeline
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

## Run
Open notebooks/main.ipynb in VS Code, select the .venv kernel, Run All.

## Test
pytest

## Output locations
figures/, data/processed/, docs/, report/
