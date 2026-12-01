import streamlit as st
import pandas as pd
from pathlib import Path
st.set_page_config(page_title='The Anatomy of Value', page_icon='📊', layout='wide')
ROOT = Path(__file__).parent
@st.cache_data
def load():
    return pd.read_csv(ROOT/'research_data.csv'),pd.read_csv(ROOT/'historical_financials.csv',parse_dates=['FiscalDate'])
d,h=load()
st.title('The Anatomy of Value')
st.caption("ACCT 3343 | QUANTITATIVE EQUITY RESEARCH")
st.title('The Anatomy of Value')
st.markdown("#### Beyond cheap stocks. Discover the financial strength behind sustainable value.")
st.caption("December 2026 | Financial strength, sustainable profitability and valuation")

with st.expander("Research purpose and investment strategy", expanded=True):
    st.markdown("""
    **Central research question**

    Which financially strong businesses offer attractive valuations supported by sustainable earning power?

    This application investigates investment opportunities across 1,136 publicly traded securities through three complementary dimensions:

    - **Financial strength:** Piotroski F-score and accounting evidence.
    - **Sustainable quality:** Historical profitability, return on capital and margin stability.
    - **Attractive valuation:** Enterprise yield, normalized earning power and free cash flow yield.

    The objective is to identify businesses that combine financial resilience, persistent profitability and attractive valuations, rather than simply selecting the cheapest stocks.
    """)
mode=st.sidebar.radio('Ranking reference',['Universe','Sector'])
sector=st.sidebar.selectbox('Sector',['All Sectors']+sorted(d.Sector.dropna().unique().tolist()))
f=st.sidebar.slider('Minimum confirmed F-score',0,9,6)
a=st.sidebar.slider('Minimum available F-score tests',0,9,8)
r=st.sidebar.slider('Minimum mean ROC (%)',0,50,0)
y=st.sidebar.slider('Minimum enterprise yield (%)',0,20,0)
w=[st.sidebar.slider(label,0,100,default) for label,default in [('Financial strength weight',30),('Quality weight',35),('Value weight',35)]]
n=st.sidebar.slider('Number of BUY candidates',1,30,10)
q,v='Quality_'+mode,'Value_'+mode
x=d.copy(); stages=[('Original universe',len(x))]
filters=[('Selected sector', x.Sector.notna() if sector=='All Sectors' else x.Sector.eq(sector)),('Comparable securities',x.CurrencyMatch.eq(True)&x.FiscalAgeDays.between(0,550)&x.TEV.gt(0)&~x.Ticker.isin(['TJX','EMP-A.TO','EMLAF'])&~x.Sector.isin(['Financials','Real Estate'])),('Financial strength',x.F_Available.ge(a)&x.F_Lower.ge(f)),('Profitability',x.MeanROC.gt(r/100)),('Valuation',x.EnterpriseYield.gt(y/100)&x.NormalizedEY.gt(0)),('Complete ranking evidence',x[[q,v,'Strength']].notna().all(axis=1))]
for label,mask in filters:
    x=x.loc[mask.reindex(x.index,fill_value=False)].copy();stages.append((label,len(x)))
if sum(w):
    x['Score']=(w[0]*x.Strength+w[1]*x[q]+w[2]*x[v])/sum(w)
    x=x.sort_values(['Score','Ticker'],ascending=[False,True])
else:
    st.warning('Choose at least one positive weight to rank securities.');x=x.iloc[:0].assign(Score=pd.Series(dtype=float))
buy=x.head(n)
tabs=st.tabs(['Overview','Screening funnel','BUY candidates','Company deep dive','Investment analysis','Methodology'])
with tabs[0]:
    c=st.columns(3);c[0].metric('Research universe',len(d));c[1].metric('Ranked candidates',len(x));c[2].metric('Model BUY candidates',len(buy))
    st.write('Strategy: identify financially strong businesses with persistent profitability and attractive earnings and cash-flow yields. Rank against a fixed market or sector reference, then select the highest-scoring eligible securities.')
    st.bar_chart(d.Sector.value_counts())
with tabs[1]:
    funnel=pd.DataFrame(stages,columns=['Stage','Remaining']);funnel['Removed']=(-funnel.Remaining.diff()).fillna(0).astype(int);st.dataframe(funnel,hide_index=True);st.bar_chart(funnel.set_index('Stage').Remaining)
with tabs[2]:
    if buy.empty: st.info('No ranked candidates under these settings. Relax the filters or adjust weights.')
    else:
        cols=['Ticker','Company','Sector','F_Lower','F_Upper',q,v,'Score'];st.dataframe(buy[cols].round(2),hide_index=True);st.bar_chart(buy.set_index('Ticker').Score);st.download_button('Download ranked candidates',x.to_csv(index=False),'ranked_candidates.csv','text/csv')
with tabs[3]:
    ticker=st.selectbox('Explore any security',d.Ticker.tolist(),index=int(d.index[d.Ticker.eq(buy.iloc[0].Ticker)][0]) if not buy.empty else 0)
    z=d.loc[d.Ticker.eq(ticker)].iloc[0];st.subheader(str(z.Company));st.write(f'Fiscal date: {z.FiscalDate} | Reporting currency: {z.FinancialCurrency}')
    st.write(f'Confirmed F-score range: {z.F_Lower:g}–{z.F_Upper:g}; available tests: {z.F_Available:g}/9')
    tests=['F_ROA','F_CFO','F_DeltaROA','F_Accrual','F_Leverage','F_Liquidity','F_NoIssuance','F_Margin','F_Turnover'];st.dataframe(pd.DataFrame({'Test':tests,'Result':['Missing' if pd.isna(z[t]) else 'Pass' if z[t]==1 else 'Fail' for t in tests]}),hide_index=True)
    hist=h[h.Ticker.eq(ticker)].sort_values('FiscalDate').set_index('FiscalDate');st.write('Historical profitability (%)');st.line_chart(hist[['ROC','GPA','GrossMargin']]*100);st.write('Historical operating earnings and free cash flow (reported currency)');st.line_chart(hist[['EBIT','FCF']]);st.dataframe(z[['MeanROC','EnterpriseYield','NormalizedEY','FCFYield','ShareGrowth','Accruals']].to_frame('Value'))
with tabs[4]:
    if buy.empty: st.info('No investment cases under current settings.')
    for _,z in buy.iterrows():
        with st.expander(f'{z.Ticker} | {z.Company} | Score {z.Score:.2f}'):
            st.write(f'Financial strength: at least {z.F_Lower:g} of nine tests passed. Quality percentile composite: {z[q]:.1f}; value composite: {z[v]:.1f}. Mean ROC is {z.MeanROC:.1%}; current enterprise yield is {z.EnterpriseYield:.1%}, compared with normalized yield of {z.NormalizedEY:.1%}.')
            risks=[]
            if z.EnterpriseYield>z.NormalizedEY: risks.append('Current earnings yield exceeds normalized yield; recent earnings may not persist.')
            if z.F_Available<9: risks.append('Incomplete F-score evidence creates uncertainty.')
            if z.FCFYield<=0: risks.append('Non-positive free cash flow yield weakens cash backing.')
            if z[q]<50: risks.append('Below-median quality composite relative to reference peers.')
            st.write('Risk: '+' '.join(risks or ['Historical profitability and valuation do not guarantee future returns; review business-specific risks.']))
            st.write('Conclusion: model BUY candidate under the selected criteria, not a guarantee of investment performance.')
with tabs[5]:
    st.markdown('**Chapter 6:** Piotroski financial strength; missing tests are unknown, not failures. Lower bound = confirmed passes; upper bound = passes plus missing tests. Strength = lower bound / 9 × 100.\n\n**Chapters 5, 7–8:** Quality averages percentiles of mean ROC, gross profit/assets and margin stability. Value averages percentiles of enterprise yield, normalized enterprise yield and FCF yield. Enterprise yield = EBIT / TEV; normalized yield uses three consecutive annual periods. ROC is pre-tax book-capital return.\n\n**Ranking:** fixed reference percentiles; sector metrics require at least ten observations. All three metrics in each composite must be available. Weights are normalized to sum to one. This is a percentile-based adaptation, not an exact replication of the textbook rank-sum model.\n\n**Limitations:** Yahoo Finance snapshot; missing or stale statements, unmatched currencies and incomplete historical coverage. Accruals use beginning assets, not ending-assets STA. No historical backtest or realized performance is claimed. BUY is a screening designation.')
    st.write('Notebook validation results');st.dataframe(pd.read_csv(ROOT/'validation_results.csv'),hide_index=True);st.write('Notebook ranking tests');st.dataframe(pd.read_csv(ROOT/'ranking_tests.csv'),hide_index=True)
