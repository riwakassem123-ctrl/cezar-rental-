import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title='Cezar Car Rental | Payment Intelligence', page_icon='🚘', layout='wide')
NAVY='#101B33'; NAVY2='#172642'; ORANGE='#F29A38'; BLUE='#5B8DEF'; PALE='#EAF0F8'; MUTED='#AAB7CC'; GREEN='#37B58A'; RED='#E56B6F'

st.markdown(f'''<style>
.stApp {{background:linear-gradient(180deg,#0B1427 0%,#101B33 100%); color:#F4F7FB;}}
[data-testid="stHeader"] {{background:rgba(0,0,0,0);}}
[data-testid="stSidebar"] {{background:#0A1324; border-right:1px solid #263652;}}
[data-testid="stMetric"] {{background:#172642; border:1px solid #2B3D5D; padding:17px 18px; border-radius:14px;}}
[data-testid="stMetricLabel"] {{color:#AAB7CC !important;}}
[data-testid="stMetricValue"] {{color:#FFFFFF !important;}}
[data-testid="stMetricDelta"] {{color:#F29A38 !important;}}
section[data-testid="stMain"] h1, section[data-testid="stMain"] h2, section[data-testid="stMain"] h3 {{color:#FFFFFF;}}
.block-container {{padding-top:1.4rem; padding-bottom:2.5rem; max-width:1500px;}}
div[data-testid="stTabs"] button {{color:#D8E1EF;}}
div[data-testid="stTabs"] button[aria-selected="true"] {{color:#F29A38; border-bottom-color:#F29A38;}}
div[data-testid="stDataFrame"] {{border:1px solid #2B3D5D; border-radius:10px;}}
.small-note {{color:#AAB7CC;font-size:0.88rem;}}
.insight {{background:#172642;border:1px solid #2B3D5D;border-left:4px solid #F29A38;padding:15px 18px;border-radius:10px;margin:8px 0;}}
.kicker {{letter-spacing:2px;color:#F29A38;font-size:0.75rem;font-weight:700;}}
</style>''', unsafe_allow_html=True)

BASE=Path(__file__).parent
FILES={2024:BASE/'data 2024(1).xlsx',2025:BASE/'data2025(1).xlsx'}

@st.cache_data
def load_data():
    frames=[]
    for year,path in FILES.items():
        if not path.exists():
            continue
        raw=pd.read_excel(path, sheet_name='rental agreement list', header=6)
        raw=raw[raw['Ref.'].astype(str).str.match(r'^N\d{2}/',na=False)].copy()
        raw['Year']=year
        raw['Date']=pd.to_datetime(raw['Date'],errors='coerce')
        raw['Out']=pd.to_datetime(raw['Out'],errors='coerce')
        raw['In']=pd.to_datetime(raw['In'],errors='coerce')
        # Convert the seven 2025 LBP agreements to USD using the project's documented rate.
        is_lbp=raw['Cur'].astype(str).str.upper().eq('LBP')
        for col in ['Rate','Due','Received','Balance']:
            raw[col]=pd.to_numeric(raw[col],errors='coerce')
            raw.loc[is_lbp,col]=raw.loc[is_lbp,col]/89500
        raw['Days']=pd.to_numeric(raw['Days'],errors='coerce')
        date_days=(raw['In']-raw['Out']).dt.days
        raw.loc[date_days.notna(),'Days']=date_days[date_days.notna()]
        raw['Days']=raw['Days'].clip(lower=0)
        raw['Balance']=raw['Balance'].fillna(0)
        raw['Due']=raw['Due'].fillna(0)
        raw['Received']=raw['Received'].fillna(0)
        raw['Outstanding']=np.where(raw['Balance']>1,'Outstanding','Paid')
        raw['Season']=np.where(raw['Date'].dt.month.between(6,8),'High Season','Low Season')
        car=raw['Car'].fillna('').astype(str).str.upper()
        def carcat(x):
            if any(k in x for k in ['BMW','MERCEDES','AUDI','PORSCHE','LEXUS','MASERATI','BENTLEY','JAGUAR','RANGE ROVER','LAND ROVER','CADILLAC','INFINITI']): return 'Luxury'
            if any(k in x for k in ['PRADO','TAHOE','LAND CRUISER','FORTUNER','PAJERO','TRAVERSE','SORENTO','GRAND CHEROKEE','PATROL','ARMADA','SEQUOIA']): return 'Large SUV'
            if any(k in x for k in ['RAV4','X-TRAIL','QASHQAI','TUCSON','SPORTAGE','CAPTIVA','SELTOS','KICKS','CRETA','COMPASS','CX-5','CR-V','ROGUE','DUSTER']): return 'Compact SUV'
            if any(k in x for k in ['SUNNY','PICANTO','YARIS','RIO','MICRA','LOGAN','SANDERO','ACCENT','COROLLA','CERATO','KIA K3','CIVIC','ELANTRA','SENTRA','VERSA']): return 'Economy'
            return 'Other'
        raw['Car Category']=car.map(carcat)
        # Corporate/individual is a transparent text-based proxy, not a verified CRM field.
        nm=raw['Name'].fillna('').astype(str).str.upper()
        corporate_terms=['S.A.R.L','SAL','S.A.L','SARL','COMPANY','CO.','LTD','CORPORATION','ESTABLISHMENT','BANK','HOTEL','UNIVERSITY','MINISTRY','ASSOCIATION','GROUP','TRADING','SERVICES']
        raw['Customer Type']=np.where(nm.apply(lambda s:any(t in s for t in corporate_terms)),'Corporate','Individual')
        raw=raw[raw['Name'].notna()].copy()
        frames.append(raw)
    if not frames: return pd.DataFrame()
    combined=pd.concat(frames,ignore_index=True)
    combined=combined.sort_values(['Name','Date','Ref.'])
    combined['Repeat Customer']=combined.groupby('Name').cumcount().gt(0).map({True:'Repeat',False:'New'})
    return combined.sort_values(['Year','Date','Ref.']).reset_index(drop=True)

df=load_data()
if df.empty:
    st.error('The Excel data files are missing. Keep both supplied XLSX files in the same folder as app.py.')
    st.stop()

# Sidebar controls
st.sidebar.markdown('<div class="kicker">CONTROL PANEL</div>',unsafe_allow_html=True)
st.sidebar.title('Explore the data')
years=sorted(df['Year'].dropna().unique())
sel_years=st.sidebar.multiselect('Year',years,default=years)
seasons=sorted(df['Season'].unique())
sel_seasons=st.sidebar.multiselect('Season',seasons,default=seasons)
cats=sorted(df['Car Category'].unique())
sel_cats=st.sidebar.multiselect('Car category',cats,default=cats)
hist=sorted(df['Repeat Customer'].unique())
sel_hist=st.sidebar.multiselect('Customer history',hist,default=hist)
status=st.sidebar.multiselect('Payment status',['Paid','Outstanding'],default=['Paid','Outstanding'])

f=df[df['Year'].isin(sel_years)&df['Season'].isin(sel_seasons)&df['Car Category'].isin(sel_cats)&df['Repeat Customer'].isin(sel_hist)&df['Outstanding'].isin(status)].copy()

st.markdown('<div class="kicker">CEZAR CAR RENTAL  /  PAYMENT INTELLIGENCE</div>',unsafe_allow_html=True)
st.title('Outstanding Payments Dashboard')
st.markdown('<p class="small-note">An interactive view of rental agreements, payment exposure, and customer patterns across 2024–2025.</p>',unsafe_allow_html=True)

if f.empty:
    st.warning('No agreements match the selected filters. Adjust the filters in the left panel.')
    st.stop()

n=len(f); out=f[f['Outstanding']=='Outstanding']; paid=f[f['Outstanding']=='Paid']
outstanding=out['Balance'].clip(lower=0).sum(); rate=len(out)/n*100
prev_year=df[df.Year.eq(2024)]; cur_year=df[df.Year.eq(2025)]

def money(x): return f'${x:,.0f}'

c1,c2,c3,c4=st.columns(4)
c1.metric('Outstanding balance',money(outstanding),help='Sum of positive agreement balances after converting LBP amounts to USD.')
c2.metric('Outstanding agreements',f'{len(out):,}',help='Agreements with a balance greater than $1.')
c3.metric('Outstanding rate',f'{rate:.1f}%',help='Outstanding agreements divided by agreements in the current filtered view.')
c4.metric('Agreements analysed',f'{n:,}')

# Navigation tabs
t1,t2,t3,t4,t5=st.tabs(['Executive Overview','Customer Patterns','Rental & Seasonality','Model Insights','Agreement Explorer'])

with t1:
    st.subheader('Payment exposure at a glance')
    a,b=st.columns([1.25,1])
    with a:
        yearly=f.groupby('Year',as_index=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum()),Exposure=('Balance',lambda x:x.clip(lower=0).sum()))
        fig=go.Figure()
        fig.add_trace(go.Bar(x=yearly.Year.astype(str),y=yearly.Agreements,name='Agreements',marker_color=BLUE))
        fig.add_trace(go.Bar(x=yearly.Year.astype(str),y=yearly.Outstanding,name='Outstanding',marker_color=ORANGE))
        fig.update_layout(barmode='group',title='Agreement volume and outstanding agreements',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',legend_title='',margin=dict(l=10,r=10,t=55,b=10),yaxis_title='Number of agreements')
        st.plotly_chart(fig,use_container_width=True)
    with b:
        status_counts=f['Outstanding'].value_counts().rename_axis('Payment status').reset_index(name='Agreements')
        fig=px.pie(status_counts,names='Payment status',values='Agreements',hole=.66,color='Payment status',color_discrete_map={'Paid':BLUE,'Outstanding':ORANGE},title='Paid vs. outstanding')
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',legend_title='',margin=dict(l=10,r=10,t=55,b=10))
        fig.update_traces(textposition='outside',textinfo='percent+label')
        st.plotly_chart(fig,use_container_width=True)
    st.subheader('Outstanding exposure by year')
    exp=f.groupby('Year',as_index=False).agg(Exposure=('Balance',lambda x:x.clip(lower=0).sum()),Outstanding_Agreements=('Outstanding',lambda x:(x=='Outstanding').sum()),Total_Agreements=('Ref.','count'))
    exp['Outstanding Rate']=100*exp.Outstanding_Agreements/exp.Total_Agreements
    exp['Exposure']=exp.Exposure.round(2)
    st.dataframe(exp.rename(columns={'Outstanding_Agreements':'Outstanding agreements','Total_Agreements':'Total agreements'}),hide_index=True,use_container_width=True)
    st.markdown('<div class="insight"><b>How to read this dashboard</b><br>Outstanding means an agreement has a remaining balance above $1. Exposure sums positive balances only; overpayments are not netted against unpaid agreements.</div>',unsafe_allow_html=True)

with t2:
    st.subheader('Which customer groups show higher outstanding rates?')
    col1,col2=st.columns(2)
    with col1:
        g=f.groupby('Repeat Customer',as_index=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum()),Exposure=('Balance',lambda x:x.clip(lower=0).sum()))
        g['Outstanding rate']=g.Outstanding/g.Agreements*100
        fig=px.bar(g,x='Repeat Customer',y='Outstanding rate',text=g['Outstanding rate'].map(lambda x:f'{x:.1f}%'),color='Repeat Customer',color_discrete_map={'New':BLUE,'Repeat':ORANGE},title='Outstanding rate: new vs. repeat')
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='Outstanding agreements (%)',xaxis_title='')
        st.plotly_chart(fig,use_container_width=True)
    with col2:
        g=f.groupby('Customer Type',as_index=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum()))
        g['Outstanding rate']=g.Outstanding/g.Agreements*100
        fig=px.bar(g,x='Customer Type',y='Outstanding rate',text=g['Outstanding rate'].map(lambda x:f'{x:.1f}%'),color='Customer Type',color_discrete_sequence=[BLUE,ORANGE],title='Outstanding rate by customer type')
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='Outstanding agreements (%)',xaxis_title='')
        st.plotly_chart(fig,use_container_width=True)
    st.caption('Customer Type is inferred from company-related terms in the customer name. It is a text-based proxy, not a confirmed company classification.')
    st.subheader('Outstanding exposure by customer history')
    g=f.groupby('Repeat Customer',as_index=False).agg(Exposure=('Balance',lambda x:x.clip(lower=0).sum()),Agreements=('Ref.','count'))
    fig=px.bar(g,x='Repeat Customer',y='Exposure',text=g.Exposure.map(money),color='Repeat Customer',color_discrete_map={'New':BLUE,'Repeat':ORANGE})
    fig.update_layout(title='Positive outstanding balance by customer history',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='USD')
    st.plotly_chart(fig,use_container_width=True)

with t3:
    st.subheader('Rental characteristics and timing')
    col1,col2=st.columns(2)
    with col1:
        g=f.groupby('Car Category',as_index=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum()))
        g['Outstanding rate']=g.Outstanding/g.Agreements*100
        fig=px.bar(g,x='Car Category',y='Outstanding rate',text=g['Outstanding rate'].map(lambda x:f'{x:.1f}%'),color='Car Category',color_discrete_sequence=[BLUE,ORANGE,'#8B9BB4',GREEN,'#B58AE5'])
        fig.update_layout(title='Outstanding rate by car category',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='Outstanding agreements (%)',xaxis_title='')
        st.plotly_chart(fig,use_container_width=True)
    with col2:
        g=f.groupby('Season',as_index=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum()))
        g['Outstanding rate']=g.Outstanding/g.Agreements*100
        fig=px.bar(g,x='Season',y='Outstanding rate',text=g['Outstanding rate'].map(lambda x:f'{x:.1f}%'),color='Season',color_discrete_map={'Low Season':BLUE,'High Season':ORANGE})
        fig.update_layout(title='Outstanding rate by season',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='Outstanding agreements (%)',xaxis_title='')
        st.plotly_chart(fig,use_container_width=True)
    st.subheader('Rental duration')
    d=f.copy(); d['Duration Group']=pd.cut(d['Days'],bins=[-0.1,3,7,14,30,90,100000],labels=['1–3 days','4–7 days','8–14 days','15–30 days','31–90 days','90+ days'])
    g=d.groupby('Duration Group',observed=False).agg(Agreements=('Ref.','count'),Outstanding=('Outstanding',lambda x:(x=='Outstanding').sum())).reset_index()
    g['Outstanding rate']=np.where(g.Agreements>0,g.Outstanding/g.Agreements*100,0)
    fig=px.bar(g,x='Duration Group',y='Outstanding rate',text=g['Outstanding rate'].map(lambda x:f'{x:.1f}%'),color_discrete_sequence=[ORANGE])
    fig.update_layout(title='Outstanding rate by rental duration',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font_color='#EAF0F8',showlegend=False,yaxis_title='Outstanding agreements (%)',xaxis_title='Rental duration')
    st.plotly_chart(fig,use_container_width=True)

with t4:
    st.subheader('What the four analytical models found')
    st.markdown('<p class="small-note">These are the previously estimated model findings. They are shown as interpretation notes, not recalculated by the dashboard filters.</p>',unsafe_allow_html=True)
    st.markdown('<div class="insight"><b>1 · Multiple Linear Regression</b><br>Amount Due was the clearest significant predictor of the outstanding amount. Low Season and Repeat Customer status were also statistically significant. Daily Rental Rate and Car Category were not statistically significant. Training R²: 38.5%.</div>',unsafe_allow_html=True)
    st.markdown('<div class="insight"><b>2 · Regression Tree</b><br>The tree segmented agreements mainly by Amount Due and customer history. The highest predicted outstanding amount was $5,663 for a high-due group containing only three agreements, so this segment should be interpreted cautiously.</div>',unsafe_allow_html=True)
    st.markdown('<div class="insight"><b>3 · Logistic Regression</b><br>Repeat customer status was the only statistically significant explanatory variable at the 5% level. Repeat customers had 14.02 times the odds of an outstanding payment compared with new customers, holding other variables constant. Sensitivity: 53.16%.</div>',unsafe_allow_html=True)
    st.markdown('<div class="insight"><b>4 · Classification Tree (CART)</b><br>CART achieved 98.91% specificity but only 23.68% sensitivity. It identified paid agreements more reliably than agreements with outstanding balances.</div>',unsafe_allow_html=True)
    st.warning('Decision-support limitation: the models did not consistently identify outstanding agreements. Use the results to guide monitoring and review, not as an automatic customer rejection rule.')

with t5:
    st.subheader('Search and inspect rental agreements')
    search=st.text_input('Search by agreement reference, customer, or vehicle')
    view=f.copy()
    if search.strip():
        s=search.strip().lower()
        mask=(view['Ref.'].astype(str).str.lower().str.contains(s,na=False)|view['Name'].astype(str).str.lower().str.contains(s,na=False)|view['Car'].astype(str).str.lower().str.contains(s,na=False))
        view=view[mask]
    show=view[['Year','Ref.','Date','Name','Car','Days','Rate','Due','Received','Balance','Outstanding','Season','Car Category','Repeat Customer']].copy()
    for col in ['Rate','Due','Received','Balance']:
        show[col]=show[col].round(2)
    st.caption(f'{len(view):,} agreements shown. Amounts are in USD.')
    st.dataframe(show,hide_index=True,use_container_width=True,height=460)
    csv=show.to_csv(index=False).encode('utf-8-sig')
    st.download_button('Download filtered agreements (CSV)',csv,'cezar_filtered_agreements.csv','text/csv')

st.markdown('---')
st.markdown('<p class="small-note">Source: Cezar Car Rental rental agreement lists for 2024 and 2025. LBP agreements converted at 89,500 LBP/USD. Outstanding status is defined as Balance greater than $1. Positive exposure sums positive balances only. Customer history is determined chronologically within each year and customer name.</p>',unsafe_allow_html=True)
