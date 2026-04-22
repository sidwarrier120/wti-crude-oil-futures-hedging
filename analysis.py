# =============================================================================
# WTI Crude Oil Futures Hedging & Forward Contract Analysis
# =============================================================================
# This script analyses optimal hedging strategies using WTI crude oil futures
# and evaluates hedged vs unhedged outcomes with full margin account tracking.
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# =============================================================================
# DATA IMPORT AND PREPROCESSING
# =============================================================================

crude_oil_futures = pd.read_excel('data/Crude_Oil_May_24.xlsx')
cushing_wti_spot = pd.read_csv('data/Cushing_OK_WTI_Spot_Price_FOB.csv', skiprows=4)
jetfuel_spot = pd.read_csv('data/U.S._Gulf_Coast_Kerosene-Type_Jet_Fuel_Spot_Price_FOB.csv', skiprows=4)

# Standardise date columns and set as index
crude_oil_futures['Date'] = pd.to_datetime(crude_oil_futures['Date'], format='%b %d, %Y')
crude_oil_futures.set_index('Date', inplace=True)

cushing_wti_spot.rename(columns={
    'Day': 'Date',
    'Cushing OK WTI Spot Price FOB  Dollars per Barrel': 'WTI Spot ($/barrel)'
}, inplace=True)
cushing_wti_spot['Date'] = pd.to_datetime(cushing_wti_spot['Date'], format='%m/%d/%Y')
cushing_wti_spot.set_index('Date', inplace=True)

jetfuel_spot.rename(columns={
    'Day': 'Date',
    'U.S. Gulf Coast Kerosene-Type Jet Fuel Spot Price FOB  Dollars per Gallon': 'Jetfuel Spot ($/gallon)'
}, inplace=True)
jetfuel_spot['Date'] = pd.to_datetime(jetfuel_spot['Date'], format='%m/%d/%Y')
jetfuel_spot.set_index('Date', inplace=True)

# Sort all datasets in ascending order
crude_oil_futures.sort_index(inplace=True)
cushing_wti_spot.sort_index(inplace=True)
jetfuel_spot.sort_index(inplace=True)

# Convert jet fuel from $/gallon to $/barrel (42 gallons per barrel)
jetfuel_spot['Jetfuel Spot ($/barrel)'] = jetfuel_spot['Jetfuel Spot ($/gallon)'] * 42

# Merge into a single master dataframe
master_df = pd.concat([crude_oil_futures, jetfuel_spot, cushing_wti_spot], axis=1, join='inner')
master_df = master_df.drop(columns=['Open', 'High', 'Low', 'Adj Close**', 'Volume'])
master_df = master_df.rename(columns={'Close*': 'Crude Fut. Close ($/barrel)'})


# =============================================================================
# SECTION 1A: OPTIMAL HEDGE RATIO
# =============================================================================
# Hedge a purchase of 2 million gallons of jet fuel on 19 March 2024 using
# WTI May 2024 futures. Hedge initiated on 15 November 2022.
# Minimum variance hedge ratio: h* = rho * (sigma_S / sigma_F)
# =============================================================================

price_diff = master_df.diff()
Q1a_sliced_df = price_diff.loc['2019-03-26':'2022-11-15']

jetfuel_spot_std = Q1a_sliced_df['Jetfuel Spot ($/barrel)'].std()
crude_futures_std = Q1a_sliced_df['Crude Fut. Close ($/barrel)'].std()
crude_jet_corr = Q1a_sliced_df[['Jetfuel Spot ($/barrel)', 'Crude Fut. Close ($/barrel)']].corr()
h_ratio = crude_jet_corr['Jetfuel Spot ($/barrel)'].iloc[1] * (jetfuel_spot_std / crude_futures_std)

jetfuel_gallons = 2_000_000
jetfuel_barrels = jetfuel_gallons / 42
long_position = h_ratio * jetfuel_barrels
no_of_contracts = round(long_position / 1000)

print(f"Section 1a: Optimal hedge = {no_of_contracts} long WTI futures contracts")


# =============================================================================
# SECTION 1B: HEDGING OUTCOME
# =============================================================================
# Net price = spot payment on 19 March 2024 minus futures P&L
# =============================================================================

Mar19_24_jetfuel_spot_gallon = master_df['Jetfuel Spot ($/gallon)'].loc['2024-03-19']
Mar19_24_payment = jetfuel_gallons * Mar19_24_jetfuel_spot_gallon

Nov15_22_futures_price_barrel = master_df['Crude Fut. Close ($/barrel)'].loc['2022-11-15']
Mar19_24_futures_price_barrel = master_df['Crude Fut. Close ($/barrel)'].loc['2024-03-19']
futures_profit = no_of_contracts * 1000 * (Mar19_24_futures_price_barrel - Nov15_22_futures_price_barrel)

net_price = Mar19_24_payment - futures_profit
net_price_per_gallon = net_price / jetfuel_gallons

print(f"\nSection 1b: Net payment = ${net_price:,.2f} | Net price per gallon = ${net_price_per_gallon:.6f}")


# =============================================================================
# SECTION 1C: BASIS RISK ANALYSIS
# =============================================================================
# Basis = (jet fuel spot - crude spot) + (crude spot - futures price)
# Sources of basis risk: cross-commodity and maturity mismatch
# =============================================================================

Mar19_24_jetfuel_spot_barrel = master_df['Jetfuel Spot ($/barrel)'].loc['2024-03-19']
Mar19_24_crude_spot_barrel = master_df['WTI Spot ($/barrel)'].loc['2024-03-19']
basis = (Mar19_24_jetfuel_spot_barrel - Mar19_24_crude_spot_barrel) + \
        (Mar19_24_crude_spot_barrel - Mar19_24_futures_price_barrel)

print(f"\nSection 1c: Basis on 19 March 2024 = ${basis:.4f}/barrel")
print(f"     Jet fuel spot:  ${Mar19_24_jetfuel_spot_barrel:.4f}/barrel")
print(f"     WTI crude spot: ${Mar19_24_crude_spot_barrel:.2f}/barrel")
print(f"     WTI futures:    ${Mar19_24_futures_price_barrel:.2f}/barrel")
print(f"     Basis risk sources: (1) Cross-commodity (crude vs jet fuel); "
      f"(2) Maturity mismatch (May 2024 futures vs March 2024 purchase)")


# =============================================================================
# SECTION 2A: FORWARD CONTRACT HEDGE - IGNORING MARGIN
# =============================================================================
# Long forward on 1.1M barrels at $78/barrel, maturing 8 Dec 2023
# Short 1,100 WTI May 2024 futures contracts entered 12 Jan 2022
# =============================================================================

long_forward_qty = 1_100_000
Dec8_forward_price = 78.00
Dec8_spot_price = master_df['WTI Spot ($/barrel)'].loc['2023-12-08']
forward_payoff = long_forward_qty * (Dec8_spot_price - Dec8_forward_price)

short_futures_contract_no = 1100
futures_contract_size = 1000
short_futures_qty = short_futures_contract_no * futures_contract_size
Jan12_22_futures_price_barrel = master_df['Crude Fut. Close ($/barrel)'].loc['2022-01-12']
Dec8_23_futures_price_barrel = master_df['Crude Fut. Close ($/barrel)'].loc['2023-12-08']
futures_payoff = short_futures_qty * (Jan12_22_futures_price_barrel - Dec8_23_futures_price_barrel)

net_position = forward_payoff + futures_payoff

print(f"\nSection 2a: Forward payoff = ${forward_payoff:,.2f}")
print(f"            Futures payoff = ${futures_payoff:,.2f}")
print(f"            Net P&L        = ${net_position:,.2f}")


# =============================================================================
# SECTION 2B: FORWARD CONTRACT HEDGE - WITH MARGIN TRACKING
# =============================================================================
# Parameters:
#   - Initial and maintenance margin: $6,000 per contract
#   - Capital account interest: 4% p.a. continuously compounded
#   - Margin account interest: 3% p.a. daily compounded
#   - Initial capital: $19,000,000
#
# Three cases are modelled:
#   Case 1: No excess margin withdrawal
#   Case 2: Excess margin withdrawn to capital account daily
#   Case 3: Futures closed out when capital account goes negative
# =============================================================================

capital_ir = 0.04
margin_ir = 0.03
days_in_year = 365

Q2b_sliced_df = master_df[['Crude Fut. Close ($/barrel)', 'WTI Spot ($/barrel)']].loc['2022-01-12':'2023-12-08']

# --- CASE 1: No excess margin withdrawal ---

margin_level = 6000 * short_futures_contract_no
total_capital = 19_000_000 - margin_level

previous_price = Q2b_sliced_df['Crude Fut. Close ($/barrel)'].iloc[0]
previous_date = Q2b_sliced_df.index[0]
capital_went_negative = False

for row in Q2b_sliced_df[1:].itertuples():
    days_diff = (row.Index - previous_date).days
    total_capital = total_capital * np.exp(capital_ir * (days_diff / days_in_year))
    margin_level = margin_level * (1 + (margin_ir / 365)) ** days_diff
    mark_to_market = (previous_price - row[1]) * short_futures_contract_no * futures_contract_size
    margin_level = margin_level + mark_to_market
    if margin_level < (6000 * short_futures_contract_no):
        total_capital = total_capital - ((6000 * short_futures_contract_no) - margin_level)
        margin_level = margin_level + ((6000 * short_futures_contract_no) - margin_level)
        print(f"Case 1: Margin call on {row.Index.date()}")
    if total_capital < 0 and not capital_went_negative:
        capital_went_negative = True
        print(f"Case 1: WARNING - Capital went negative on {row.Index.date()}: "
              f"${total_capital:,.2f}. Fund would be insolvent in practice.")
    previous_price = row[1]
    previous_date = row.Index

# Forward settled on 8 Dec; apply overnight interest on combined balance to get 9 Dec figure
total_capital = total_capital + forward_payoff
total_capital = total_capital * np.exp(capital_ir * (1 / days_in_year))
margin_level = margin_level * (1 + (margin_ir / 365)) ** 1
hedge_fund_total_cap_case1 = total_capital + margin_level

print(f"\nCase 1: Final capital (9 Dec 2023)  = ${hedge_fund_total_cap_case1:,.2f}")
print(f"Case 1: Increase from $19M          = ${hedge_fund_total_cap_case1 - 19_000_000:,.2f}")
print(f"Case 1: Exceeds Section 2a net P&L by ${hedge_fund_total_cap_case1 - 19_000_000 - net_position:,.2f}\n")


# --- CASE 2: Excess margin withdrawn to capital account daily ---

margin_level_2 = 6000 * short_futures_contract_no
total_capital_2 = 19_000_000 - margin_level_2

previous_price = Q2b_sliced_df['Crude Fut. Close ($/barrel)'].iloc[0]
previous_date = Q2b_sliced_df.index[0]
capital_went_negative_2 = False

for row in Q2b_sliced_df[1:].itertuples():
    days_diff = (row.Index - previous_date).days
    total_capital_2 = total_capital_2 * np.exp(capital_ir * (days_diff / days_in_year))
    margin_level_2 = margin_level_2 * (1 + (margin_ir / 365)) ** days_diff
    mark_to_market = (previous_price - row[1]) * short_futures_contract_no * futures_contract_size
    margin_level_2 = margin_level_2 + mark_to_market
    if margin_level_2 < (6000 * short_futures_contract_no):
        total_capital_2 = total_capital_2 - ((6000 * short_futures_contract_no) - margin_level_2)
        margin_level_2 = margin_level_2 + ((6000 * short_futures_contract_no) - margin_level_2)
        print(f"Case 2: Margin call on {row.Index.date()}")
    if margin_level_2 > (6000 * short_futures_contract_no):
        excess = margin_level_2 - (6000 * short_futures_contract_no)
        margin_level_2 -= excess
        total_capital_2 += excess
    if total_capital_2 < 0 and not capital_went_negative_2:
        capital_went_negative_2 = True
        print(f"Case 2: WARNING - Capital went negative on {row.Index.date()}: "
              f"${total_capital_2:,.2f}. Fund would be insolvent in practice.")
    previous_price = row[1]
    previous_date = row.Index

total_capital_2 = total_capital_2 + forward_payoff
total_capital_2 = total_capital_2 * np.exp(capital_ir * (1 / days_in_year))
margin_level_2 = margin_level_2 * (1 + (margin_ir / 365)) ** 1
hedge_fund_total_cap_case2 = total_capital_2 + margin_level_2

print(f"\nCase 2: Final capital (9 Dec 2023)  = ${hedge_fund_total_cap_case2:,.2f}")
print(f"Case 2: Increase from $19M          = ${hedge_fund_total_cap_case2 - 19_000_000:,.2f}")
print(f"Case 2: Exceeds Case 1 by           = ${hedge_fund_total_cap_case2 - hedge_fund_total_cap_case1:,.2f} "
      f"(higher interest on capital account at 4% vs 3%)\n")


# --- CASE 3: Futures closed out when capital account goes negative ---

margin_level_3 = 6000 * short_futures_contract_no
total_capital_3 = 19_000_000 - margin_level_3

previous_price = Q2b_sliced_df['Crude Fut. Close ($/barrel)'].iloc[0]
previous_date = Q2b_sliced_df.index[0]
futures_closed = False
capital_went_negative_3 = False

for row in Q2b_sliced_df[1:].itertuples():
    days_diff = (row.Index - previous_date).days
    total_capital_3 = total_capital_3 * np.exp(capital_ir * (days_diff / days_in_year))
    if not futures_closed:
        margin_level_3 = margin_level_3 * (1 + (margin_ir / 365)) ** days_diff
        mark_to_market = (previous_price - row[1]) * short_futures_contract_no * futures_contract_size
        margin_level_3 = margin_level_3 + mark_to_market
        if margin_level_3 < (6000 * short_futures_contract_no):
            shortfall = (6000 * short_futures_contract_no) - margin_level_3
            total_capital_3 -= shortfall
            margin_level_3 += shortfall
            print(f"Case 3: Margin call on {row.Index.date()}")
        if total_capital_3 < 0 and not capital_went_negative_3:
            capital_went_negative_3 = True
            negative_balance = total_capital_3
            total_capital_3 = total_capital_3 + margin_level_3
            margin_level_3 = 0
            futures_closed = True
            print(f"Case 3: WARNING - Capital went negative on {row.Index.date()}: ${negative_balance:,.2f}.")
            print(f"Case 3: Futures closed out at ${row[1]:.2f}/barrel.")
            print(f"Case 3: Margin account returned to capital. Remaining capital: ${total_capital_3:,.2f}")
    previous_price = row[1]
    previous_date = row.Index

total_capital_3 = total_capital_3 + forward_payoff
total_capital_3 = total_capital_3 * np.exp(capital_ir * (1 / days_in_year))
hedge_fund_total_cap_case3 = total_capital_3

print(f"\nCase 3: Final capital (9 Dec 2023)  = ${hedge_fund_total_cap_case3:,.2f}")
print(f"Case 3: Loss from $19M              = ${19_000_000 - hedge_fund_total_cap_case3:,.2f}")

print(f"\nSection 2b Summary:")
print(f"  Case 1 (no excess withdrawal):    ${hedge_fund_total_cap_case1:,.2f}")
print(f"  Case 2 (with excess withdrawal):  ${hedge_fund_total_cap_case2:,.2f}")
print(f"  Case 3 (close out on insolvency): ${hedge_fund_total_cap_case3:,.2f}")


# =============================================================================
# SECTION 2C: UNHEDGED SCENARIO
# =============================================================================
# Capital grows at 4% p.a. continuously compounded from 12 Jan 2022 to 8 Dec 2023.
# Forward loss absorbed on 8 Dec 2023, then one final day of overnight interest applied.
# =============================================================================

no_of_days_to_settlement = (pd.to_datetime('2023-12-08') - pd.to_datetime('2022-01-12')).days
initial_capital = 19_000_000
capital_growth_8Dec23 = initial_capital * np.exp(capital_ir * (no_of_days_to_settlement / days_in_year))
capital_after_settlement = capital_growth_8Dec23 + forward_payoff
unhedged_total_capital = capital_after_settlement * np.exp(capital_ir * (1 / days_in_year))

print(f"\nSection 2c: Unhedged final capital (9 Dec 2023) = ${unhedged_total_capital:,.2f}")
print(f"Section 2c: Loss from $19M                      = ${19_000_000 - unhedged_total_capital:,.2f}")


# =============================================================================
# SECTION 2D: DISCUSSION SUMMARY
# =============================================================================

print("\nSection 2d - Part 1: Ignoring margin, net profit = $4,708,000.")
print("  Forward loss: -$7,843,000 (spot $70.87 vs forward $78.00)")
print("  Futures gain: +$12,551,000 (entry $82.64 vs exit $71.23)")
print("  Net = $4.28/barrel x 1,100,000 barrels")

print("\nSection 2d - Part 2: With margin tracking:")
print(f"  Case 1: ${hedge_fund_total_cap_case1:,.2f} (+${hedge_fund_total_cap_case1 - 19_000_000:,.2f} from $19M)")
print(f"  Case 2: ${hedge_fund_total_cap_case2:,.2f} (+${hedge_fund_total_cap_case2 - 19_000_000:,.2f} from $19M)")
print(f"  Case 2 exceeds Case 1 by ${hedge_fund_total_cap_case2 - hedge_fund_total_cap_case1:,.2f} "
      f"due to higher interest on capital account (4% vs 3%)")
print(f"  17 margin calls Jan-Mar 2022 driven by price spike to $123.70 on 8 Mar 2022")
print(f"  Capital went negative from 14 Feb 2022 in Cases 1 and 2")
print(f"  Case 3 (forced close-out): capital reached -$1,659,406.08, margin returned leaving")
print(f"  $4,940,593.92. Capital grew to $5,312,345.74 by 8 Dec 2023 but forward loss of")
print(f"  -$7,843,000 resulted in final capital of -$2,530,931.61 — worse than unhedged "
      f"by $15,192,978.25")

print("\nSection 2d - Part 3: Unhedged scenario:")
print(f"  Capital grew to $20,503,659.10 by 8 Dec 2023 (+$1,503,659.10)")
print(f"  Forward loss of -$7,843,000 resulted in final capital of ${unhedged_total_capital:,.2f}")
print(f"  Loss of ${19_000_000 - unhedged_total_capital:,.2f} from initial $19M")


# =============================================================================
# VISUALISATION: CAPITAL AND MARGIN ACCOUNT BALANCES OVER TIME
# =============================================================================

# Rebuild Case 1 daily records for plotting
margin_level = 6000 * short_futures_contract_no
total_capital = 19_000_000 - margin_level
previous_price = Q2b_sliced_df['Crude Fut. Close ($/barrel)'].iloc[0]
previous_date = Q2b_sliced_df.index[0]

records_case1 = [{'Date': previous_date, 'Futures Price': previous_price,
                  'Capital Account': total_capital, 'Margin Account': margin_level,
                  'Mark to Market': 0, 'Margin Call': False}]

for row in Q2b_sliced_df[1:].itertuples():
    days_diff = (row.Index - previous_date).days
    total_capital = total_capital * np.exp(capital_ir * (days_diff / days_in_year))
    margin_level = margin_level * (1 + (margin_ir / 365)) ** days_diff
    mark_to_market = (previous_price - row[1]) * short_futures_contract_no * futures_contract_size
    margin_level += mark_to_market
    margin_call = False
    if margin_level < (6000 * short_futures_contract_no):
        shortfall = (6000 * short_futures_contract_no) - margin_level
        total_capital -= shortfall
        margin_level += shortfall
        margin_call = True
    records_case1.append({'Date': row.Index, 'Futures Price': row[1],
                          'Capital Account': total_capital, 'Margin Account': margin_level,
                          'Mark to Market': mark_to_market, 'Margin Call': margin_call})
    previous_price = row[1]
    previous_date = row.Index

df_case1 = pd.DataFrame(records_case1).set_index('Date')

# Rebuild Case 2 daily records for plotting
margin_level_2 = 6000 * short_futures_contract_no
total_capital_2 = 19_000_000 - margin_level_2
previous_price = Q2b_sliced_df['Crude Fut. Close ($/barrel)'].iloc[0]
previous_date = Q2b_sliced_df.index[0]

records_case2 = [{'Date': previous_date, 'Futures Price': previous_price,
                  'Capital Account': total_capital_2, 'Margin Account': margin_level_2,
                  'Mark to Market': 0, 'Margin Call': False, 'Excess Withdrawal': 0}]

for row in Q2b_sliced_df[1:].itertuples():
    days_diff = (row.Index - previous_date).days
    total_capital_2 = total_capital_2 * np.exp(capital_ir * (days_diff / days_in_year))
    margin_level_2 = margin_level_2 * (1 + (margin_ir / 365)) ** days_diff
    mark_to_market = (previous_price - row[1]) * short_futures_contract_no * futures_contract_size
    margin_level_2 += mark_to_market
    margin_call = False
    excess_withdrawal = 0
    if margin_level_2 < (6000 * short_futures_contract_no):
        shortfall = (6000 * short_futures_contract_no) - margin_level_2
        total_capital_2 -= shortfall
        margin_level_2 += shortfall
        margin_call = True
    if margin_level_2 > (6000 * short_futures_contract_no):
        excess_withdrawal = margin_level_2 - (6000 * short_futures_contract_no)
        margin_level_2 -= excess_withdrawal
        total_capital_2 += excess_withdrawal
    records_case2.append({'Date': row.Index, 'Futures Price': row[1],
                          'Capital Account': total_capital_2, 'Margin Account': margin_level_2,
                          'Mark to Market': mark_to_market, 'Margin Call': margin_call,
                          'Excess Withdrawal': excess_withdrawal})
    previous_price = row[1]
    previous_date = row.Index

df_case2 = pd.DataFrame(records_case2).set_index('Date')

# Plot
fig, axes = plt.subplots(3, 1, figsize=(14, 14), sharex=True)
fig.suptitle('Capital and Margin Account Balances Over Time\n(12 Jan 2022 - 8 Dec 2023)',
             fontsize=14, fontweight='bold')

margin_call_dates = df_case1[df_case1['Margin Call']].index

axes[0].plot(df_case1.index, df_case1['Capital Account'] / 1e6, color='steelblue',
             linewidth=1.5, label='Case 1 - No Excess Withdrawal')
axes[0].plot(df_case2.index, df_case2['Capital Account'] / 1e6, color='darkorange',
             linewidth=1.5, linestyle='--', label='Case 2 - With Excess Withdrawal')
axes[0].axhline(y=0, color='red', linewidth=1, linestyle=':', label='Zero line')
for d in margin_call_dates:
    axes[0].axvline(x=d, color='red', alpha=0.15, linewidth=1)
axes[0].set_ylabel('Capital Account (USD Millions)')
axes[0].set_title('Capital Account Balance')
axes[0].legend(fontsize=9)
axes[0].grid(True, alpha=0.3)

axes[1].plot(df_case1.index, df_case1['Margin Account'] / 1e6, color='steelblue',
             linewidth=1.5, label='Case 1 - No Excess Withdrawal')
axes[1].plot(df_case2.index, df_case2['Margin Account'] / 1e6, color='darkorange',
             linewidth=1.5, linestyle='--', label='Case 2 - With Excess Withdrawal')
axes[1].axhline(y=6.6, color='red', linewidth=1, linestyle=':', label='Maintenance Level ($6.6M)')
for d in margin_call_dates:
    axes[1].axvline(x=d, color='red', alpha=0.15, linewidth=1)
axes[1].set_ylabel('Margin Account (USD Millions)')
axes[1].set_title('Margin Account Balance')
axes[1].legend(fontsize=9)
axes[1].grid(True, alpha=0.3)

axes[2].plot(df_case1.index, df_case1['Futures Price'], color='green',
             linewidth=1.5, label='WTI Futures Close Price')
for d in margin_call_dates:
    axes[2].axvline(x=d, color='red', alpha=0.15, linewidth=1)
axes[2].set_ylabel('Futures Price (USD/barrel)')
axes[2].set_title('WTI May 2024 Futures Close Price')
axes[2].legend(fontsize=9)
axes[2].grid(True, alpha=0.3)
axes[2].set_xlabel('Date')

red_patch = mpatches.Patch(color='red', alpha=0.15, label='Margin Call Days')
fig.legend(handles=[red_patch], loc='lower center', ncol=1, fontsize=9, bbox_to_anchor=(0.5, 0.01))

plt.tight_layout(rect=[0, 0.02, 1, 1])
plt.savefig('outputs/account_balances.png', dpi=150, bbox_inches='tight')
plt.show()
print("Chart saved to outputs/account_balances.png")
