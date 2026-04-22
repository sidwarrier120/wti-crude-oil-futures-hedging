# WTI Crude Oil Futures Hedging & Forward Contract Analysis

## Overview
This project analyses optimal hedging strategies using WTI crude oil futures contracts
and evaluates hedged vs unhedged forward contract outcomes with margin account tracking.

## Objectives
- Calculate the optimal hedge ratio for a jet fuel purchase using WTI crude oil futures
- Determine the net hedging outcome including basis risk analysis
- Model a forward contract hedge with full daily margin account tracking
- Compare hedged, unhedged, and insolvent close-out scenarios

## Data
- **Source:** Yahoo Finance (futures), U.S. Energy Information Administration (spot prices)
- **Frequency:** Daily
- **Assets:** WTI May 2024 futures, WTI crude oil spot price, U.S. Gulf Coast jet fuel spot price

## Methodology
1. Clean and preprocess futures and spot price data across three sources
2. Calculate minimum variance hedge ratio using correlation and standard deviation of price changes
3. Compute net hedging outcome accounting for futures P&L and spot market payment
4. Track daily margin account balance including mark-to-market, margin calls, and interest accrual
5. Model three cases: no excess withdrawal, excess margin withdrawn to cash, and close-out on insolvency
6. Calculate unhedged forward contract outcome for comparison

## Key Concepts
- Minimum variance hedge ratio
- Basis risk
- Daily mark-to-market settlement
- Continuous and daily compounding interest
- Margin calls and maintenance margin
- Forward contract cash settlement
- Cross-commodity hedging

## Results
The model successfully:
- Determines an optimal hedge of 19 long WTI futures contracts for a 2 million gallon jet fuel purchase
- Computes a net hedged price of $2.7038/gallon vs a spot price of $2.671/gallon on 19 March 2024
- Identifies basis risk from both cross-commodity and maturity mismatch sources
- Produces a net profit of $4,708,000 on the forward hedge before accounting for margin and interest
- Demonstrates that excess margin withdrawal (Case 2) yields $771,485 more than Case 1 due to higher cash interest
- Shows that forced close-out on insolvency (Case 3) results in a loss of $21.5M — worse than the unhedged case

## Next Steps
- Extend margin tracking to account for intraday price movements
- Model partial close-out scenarios where only a portion of contracts are liquidated
- Apply tailing the hedge adjustment to the optimal contract calculation
- Compare hedge performance across different futures maturities
