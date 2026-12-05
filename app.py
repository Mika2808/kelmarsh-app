import datetime as dt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from src.data import sample_data, fleet_summary, RATED_MW, TURBINES
from components.wind_map import render

st.set_page_config(page_title='Kelmarsh Wind Farm Analytics',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
[data-testid="stSidebar"]{background:#101f30;color:#dce5eb}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,[data-testid="stSidebar"] label,[data-testid="stSidebar"] label span{color:#dce5eb!important}
[data-testid="stSidebar"] [data-baseweb="select"]{color:#101f30}
[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"]{background:white;border-radius:8px}
[data-testid="stMetric"]{border:1px solid #dce5eb;padding:16px}
.block-container{padding-top:2rem;padding-bottom:2rem}h1{font-size:28px}h3{font-size:17px}
</style>''',unsafe_allow_html=True)
TEAL='#008B87'; LIGHT='#8BCBC3'; COLORS=['#E5F1ED','#B8DDD6','#7CC4B7','#3AA99B','#008B87']
PAGES={'Farm Overview':'Production, resource and fleet health at a glance.', 'Wind Map':'Explore turbine output and wind conditions in space and time.', 'Historical Analysis':'Identify long-term trends and seasonal patterns.', 'Turbine Comparison':'Benchmark production and variability across the fleet.', 'Events & Performance':'Investigate downtime, operational events and data integrity.', 'Wind & Seasonal':'Understand the wind resource and turbine response.'}

@st.cache_data(show_spinner=False,max_entries=2)
def load(year):
    return sample_data(year)


def chart(fig,height=300):
    fig.update_layout(height=height,margin=dict(l=12,r=12,t=12,b=12),paper_bgcolor='white',plot_bgcolor='white',font=dict(color='#536779',size=12),legend=dict(orientation='h'),colorway=[TEAL,LIGHT,'#90A1B1','#C34C4F','#AC741B'])
    fig.update_xaxes(showgrid=False);fig.update_yaxes(gridcolor='#E1E9EF')
    st.plotly_chart(fig,use_container_width=True,config={'displaylogo':False,'displayModeBar':False})


def title(name,sub=''):
    st.markdown(f'**{name}**')
    if sub: st.caption(sub)


def aggregate(df,freq):
    return df.set_index('timestamp').energy_mwh.resample(freq).sum(min_count=1)

with st.sidebar:
    st.markdown('### K / KELMARSH')
    st.caption('WIND FARM ANALYTICS')
    st.markdown('**12.3 MW** / 6 turbines')
    st.divider(); st.caption('WORKSPACE')
    page=st.radio('Workspace',list(PAGES),format_func=lambda p:f'{list(PAGES).index(p)+1:02d}   {p}',label_visibility='collapsed')
    st.divider(); st.caption('GLOBAL FILTERS')
    year=st.selectbox('Year',[2025,2024],key='year')
    turbines=st.multiselect('Turbines',TURBINES,default=TURBINES,format_func=lambda t:f'Kelmarsh {t}')
    start,end=dt.date(year,1,1),dt.date(year,12,31)
    dates=st.date_input('Date range',(start,end),min_value=start,max_value=end,key=f'dates_{year}')
    st.caption(f'{len(turbines)} of 6 turbines selected · All timestamps in UTC')
st.title(page);st.caption(PAGES[page]);st.info('Illustrative sample data · Synthetic measurements only; not for operational decisions.')
if not turbines or not isinstance(dates,(tuple,list)) or len(dates)!=2:
    st.warning('No data in this range. Select turbines and a complete date range.');st.stop()
a,b=dates
full=load(year)
mask=full.turbine.isin(turbines)&(full.timestamp>=pd.Timestamp(a,tz='UTC'))&(full.timestamp<pd.Timestamp(b+dt.timedelta(days=1),tz='UTC'))
df=full.loc[mask].copy()
if df.empty: st.warning('No data in this range.');st.stop()
s=fleet_summary(df);s['name']=['Kelmarsh '+str(i) for i in s.index]

if page=='Farm Overview':
    energy=s.energy_mwh.sum(min_count=1);cf=100*energy/(len(df)*RATED_MW/6)
    avail=100*df.status.isin(['Generating','Standby','Curtailed']).sum()/max(1,df.power_mw.notna().sum())
    cols=st.columns(4)
    for c,label,value in zip(cols,['Net energy','Capacity factor','Average wind speed','Availability'],[f'{energy/1000:,.2f} GWh',f'{cf:.1f} %',f'{df.wind_ms.mean():.1f} m/s',f'{avail:.1f} %']): c.metric(label,value)
    left,right=st.columns([2,1])
    with left, st.container(border=True):
        title('Monthly energy','Net energy · MWh');m=aggregate(df,'MS');chart(go.Figure(go.Bar(x=m.index.strftime('%b'),y=m,marker_color=LIGHT)),390)
    with right, st.container(border=True):
        title('Turbine ranking','Sorted by net energy');r=s.sort_values('energy_mwh',ascending=False);st.dataframe(r.assign(Energy_GWh=r.energy_mwh/1000)[['name','Energy_GWh','cf_pct']].rename(columns={'name':'Turbine','Energy_GWh':'Energy (GWh)','cf_pct':'CF (%)'}),hide_index=True,use_container_width=True);st.metric('Fleet total',f'{energy/1000:.2f} GWh')
elif page=='Wind Map':
    day=st.date_input('Playback date',a,min_value=a,max_value=b,key=f'playback_{year}_{a}_{b}')
    daydata=df[(df.timestamp>=pd.Timestamp(day,tz='UTC'))&(df.timestamp<pd.Timestamp(day+dt.timedelta(days=1),tz='UTC'))]
    components.html(render(daydata,turbines),height=690,scrolling=True)
elif page=='Historical Analysis':
    resolution=st.radio('Aggregation',['Daily','Monthly','Yearly'],index=1,horizontal=True);freq={'Daily':'D','Monthly':'MS','Yearly':'YS'}[resolution]
    with st.container(border=True):
        title('Energy through time','Net energy · MWh');m=aggregate(df,freq);chart(go.Figure(go.Scatter(x=m.index,y=m,mode='lines+markers',line_color=TEAL)),300)
    with st.container(border=True):
        title('Daily generation calendar','Net energy · MWh/day');daily=aggregate(df,'D');idx=daily.index;first=idx[0]-pd.Timedelta(days=idx[0].weekday());weeks=((idx-first).days//7).astype(int);z=np.full((7,int(max(weeks))+1),np.nan);z[idx.weekday,weeks]=daily.to_numpy();chart(go.Figure(go.Heatmap(z=z,x=list(range(1,z.shape[1]+1)),y=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],colorscale=COLORS,xgap=3,ygap=3,hovertemplate='Week %{x} · %{y}<br>%{z:.1f} MWh<extra></extra>')).update_yaxes(autorange='reversed'),240)
elif page=='Turbine Comparison':
    left,right=st.columns([2,3]);r=s.sort_values('energy_mwh')
    with left,st.container(border=True):
        title('Energy ranking','GWh · higher is better');chart(go.Figure(go.Bar(x=r.energy_mwh/1000,y=r.name,orientation='h',marker_color=LIGHT)),280)
    with right,st.container(border=True):
        title('Turbine × month','Net energy · MWh');p=df.assign(month=df.timestamp.dt.month).pivot_table(index='turbine',columns='month',values='energy_mwh',aggfunc=lambda x:x.sum(min_count=1));chart(go.Figure(go.Heatmap(z=p.to_numpy(),x=[dt.date(year,int(i),1).strftime('%b') for i in p.columns],y=['K'+str(i) for i in p.index],colorscale=COLORS)),280)
    left,right=st.columns([2,3])
    with left,st.container(border=True):
        title('Power distribution','10-minute active power · MW');fig=go.Figure();
        for i,g in df.groupby('turbine'): fig.add_trace(go.Box(y=g.power_mw,name=f'K{i}',marker_color=LIGHT,boxpoints=False))
        chart(fig,290)
    with right,st.container(border=True):
        title('Fleet comparison','Sort by clicking a column heading');st.dataframe(s[['name','energy_mwh','cf_pct','availability_pct','mean_wind']].round(2).rename(columns={'name':'Turbine','energy_mwh':'Energy (MWh)','cf_pct':'CF (%)','availability_pct':'Availability (%)','mean_wind':'Wind (m/s)'}),hide_index=True,use_container_width=True)
elif page=='Events & Performance':
    day=st.date_input('Timeline date',a,min_value=a,max_value=b,key=f'events_{year}_{a}_{b}')
    with st.container(border=True):
        title('Turbine event timeline','State by 10-minute interval · UTC');d=df[df.timestamp.dt.date==day];states=['Generating','Standby','Curtailed','Fault','Maintenance','No data'];colors=['#B8DDD6','#DCE5EB','#CB963E','#C34C4F','#90A1B1','#697B8B'];p=d.pivot(index='turbine',columns='timestamp',values='status');z=p.apply(lambda col:col.map(dict(zip(states,range(6)))));scale=[]
        for j,c in enumerate(colors):scale.extend([[j/6,c],[(j+1)/6,c]])
        fig=go.Figure(go.Heatmap(z=z.to_numpy(),x=p.columns,y=['Kelmarsh '+str(i) for i in p.index],text=p.to_numpy(),colorscale=scale,zmin=-.5,zmax=5.5,showscale=False,hovertemplate='%{y}<br>%{x}<br>%{text}<extra></extra>'));chart(fig,270)
    left,right=st.columns([2,1])
    with left,st.container(border=True):
        title('Event count and duration','Contiguous runs per turbine within selected range');d=df.sort_values(['turbine','timestamp']);new=d.status.ne(d.status.shift())|d.turbine.ne(d.turbine.shift());e=d.assign(event=new).groupby('status').agg(count=('event','sum'),intervals=('event','size')).drop(index=['Generating','Standby'],errors='ignore');e['hours']=e.intervals/6;st.dataframe(e[['count','hours']].round(2),use_container_width=True)
    with right,st.container(border=True):
        title('Data quality');valid=df.power_mw.notna().mean();st.metric('Completeness',f'{100*valid:.1f}%');st.progress(float(valid));st.metric('Missing intervals',f'{df.power_mw.isna().sum():,}');st.caption('Synthetic quality flags; actual validation rules pending.')
elif page=='Wind & Seasonal':
    season=st.selectbox('Season',['All seasons','DJF','MAM','JJA','SON']);months={'DJF':[12,1,2],'MAM':[3,4,5],'JJA':[6,7,8],'SON':[9,10,11]};d=df if season=='All seasons' else df[df.timestamp.dt.month.isin(months[season])]
    if d.empty:st.warning('No data in this season.');st.stop()
    left,right=st.columns([2,3])
    with left,st.container(border=True):
        title('Wind rose','Direction of origin · frequency');w=d.dropna(subset=['direction_deg','wind_ms']).copy();w['sector']=((w.direction_deg+11.25)//22.5*22.5)%360;w['speed']=pd.cut(w.wind_ms,[-np.inf,4,8,np.inf],labels=['0–4 m/s','4–8 m/s','>8 m/s']);g=w.groupby(['sector','speed'],observed=True).size().reset_index(name='count');fig=go.Figure()
        for band,h in g.groupby('speed',observed=True):fig.add_trace(go.Barpolar(r=100*h['count']/max(1,len(w)),theta=h.sector,width=21,name=str(band)))
        fig.update_layout(polar=dict(angularaxis=dict(direction='clockwise',rotation=90),radialaxis=dict(ticksuffix='%')));chart(fig,310)
    with right,st.container(border=True):
        title('Wind speed distribution','Hub-height wind speed · 1 m/s bins');chart(go.Figure(go.Histogram(x=d.wind_ms,xbins=dict(start=0,end=30,size=1),histnorm='percent',marker_color=TEAL)),310)
    left,right=st.columns([3,2])
    with left,st.container(border=True):
        title('Power curve','Sampled 10-minute records');v=d.dropna(subset=['wind_ms','power_mw']);v=v.sample(min(5000,len(v)),random_state=42);fig=go.Figure(go.Scattergl(x=v.wind_ms,y=v.power_mw,mode='markers',marker=dict(size=3,color=LIGHT,opacity=.55)));fig.add_hline(y=RATED_MW,line_dash='dash',line_color='#C34C4F');chart(fig,290)
    with right,st.container(border=True):
        title('Monthly wind profile','Mean wind speed');m=d.set_index('timestamp').wind_ms.resample('MS').mean();chart(go.Figure(go.Scatter(x=m.index,y=m,mode='lines+markers',line_color=TEAL)),290)
st.caption('Kelmarsh Wind Farm Analytics / '+page+' · Synthetic data · 10-minute resolution · UTC')
