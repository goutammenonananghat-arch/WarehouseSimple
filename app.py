import streamlit as st
import pandas as pd
import altair as alt
from data_manager import read_data, read_labels, save_data
from optimizer import optimize, cost_breakdown

st.set_page_config(page_title='Warehouse Strategy Optimizer', layout='wide')
st.title('Warehouse Strategy Optimizer')
p, monthly = read_data()


def choices(options, current):
    """Dropdown options that always include the value currently stored in Excel."""
    return sorted({float(v) for v in options} | {float(current)})


L, sections, throughput = read_labels()

with st.form('inputs'):
    st.subheader('Inputs from master_data.xlsx')
    st.caption('Each field is a cell in the master Excel file; the cell address is shown in brackets.')
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f'**{sections[0]}**')
        p['construction'] = st.number_input(L['construction'], min_value=0.0, value=p['construction'], step=0.5, format='%.2f',
                                            help='$ per sq ft')
        lives = choices([10, 15, 20, 25, 30, 40, 50, 60], p['life'])
        p['life'] = st.selectbox(L['life'], lives, index=lives.index(p['life']), format_func=lambda v: f'{v:g}',
                                 help='Years over which construction cost is amortized')
        p['fixed'] = st.number_input(L['fixed'], min_value=0.0, value=p['fixed'], step=0.5, format='%.2f',
                                     help='$ per sq ft per year')
        p['private_operating'] = st.number_input(L['private_operating'], min_value=0.0, value=p['private_operating'], step=0.005, format='%.3f',
                                                 help='$ per kg')

    with col2:
        st.markdown(f'**{sections[1]}**')
        p['rental_storage'] = st.number_input(L['rental_storage'], min_value=0.0, value=p['rental_storage'], step=0.005, format='%.3f',
                                              help='$ per kg per month')
        p['rental_handling'] = st.number_input(L['rental_handling'], min_value=0.0, value=p['rental_handling'], step=0.005, format='%.3f',
                                               help='$ per kg')

    with col3:
        st.markdown(f'**{sections[2]}**')
        p['turnover'] = st.number_input(L['turnover'], min_value=0.0, max_value=0.999999, value=p['turnover'], step=0.01, format='%.4f',
                                        help='Fraction, e.g. 0.6667 = 2/3')
        p['volume'] = st.number_input(L['volume'], min_value=0.000001, value=p['volume'], step=0.05, format='%.2f')
        heights = choices([8, 10, 12, 15, 20, 25, 30, 40], p['height'])
        p['height'] = st.selectbox(L['height'], heights, index=heights.index(p['height']), format_func=lambda v: f'{v:g}',
                                   help='Feet')
        p['storage_share'] = st.slider(L['storage_share'], 0.05, 1.0, p['storage_share'], step=0.05)
        p['utilization'] = st.slider(L['utilization'], 0.05, 1.0, p['utilization'], step=0.05)
        blocks = choices([1000, 2000, 2500, 5000, 10000, 20000, 25000], p['block'])
        p['block'] = st.selectbox(L['block'], blocks, index=blocks.index(p['block']), format_func=lambda v: f'{v:,.0f}')

    st.subheader(f'{throughput} (B3:B14)')
    st.caption('Click a cell to edit it.')
    month_names = [m for m, q in monthly]
    edited = st.data_editor(
        pd.DataFrame([[float(q) for m, q in monthly]], columns=[m.strip() for m in month_names], index=[throughput]),
        width='stretch',
        column_config={m.strip(): st.column_config.NumberColumn(min_value=0.0, step=10000.0, format='%,.0f') for m in month_names},
    )
    monthly = [[m, float(edited.iloc[0, i])] for i, m in enumerate(month_names)]
    apply = st.form_submit_button('Apply changes and optimize', type='primary')

if not apply:
    p, monthly = read_data()
size, cost, rows, results = optimize(p, monthly)
if apply:
    try:
        save_data(p, monthly, size, cost, rows)
        st.success('Master Excel file updated.')
    except OSError:
        st.error('Could not save. Close the Excel file and try again.')

parts = cost_breakdown(p, monthly, size)
names = list(parts)
private_total = sum(parts[n] for n in names[:3])
rental_total = sum(parts[n] for n in names[3:])

st.divider()
st.subheader('Results')
m1, m2, m3, m4 = st.columns(4)
m1.metric('Optimal private warehouse', f'{size:,.0f} sq ft')
m2.metric('Private warehouse cost (per year)', f'${private_total:,.2f}')
m3.metric('Rental warehouse cost (per year)', f'${rental_total:,.2f}')
m4.metric('Total annual cost to organization', f'${cost:,.2f}')

with st.expander('Cost breakdown (Excel Cost Table E25:E30)', expanded=True):
    breakdown = pd.DataFrame(
        [[n, 'Private' if i < 3 else 'Rental', parts[n]] for i, n in enumerate(names)]
        + [['Minimum Total Cost', 'Total', cost]],
        columns=['Cost item', 'Warehouse', 'Annual cost ($)'])
    st.dataframe(breakdown.style.format({'Annual cost ($)': '${:,.2f}'}), width='stretch', hide_index=True)

left, right = st.columns(2)

with left:
    st.subheader('Total annual cost by private warehouse size')
    cost_df = pd.DataFrame(results, columns=['Size', 'Cost'])
    cost_df['Option'] = ['Optimal' if s == size else 'Other' for s in cost_df['Size']]
    chart = alt.Chart(cost_df).mark_bar().encode(
        x=alt.X('Size:O', title='Private warehouse size (sq ft)', axis=alt.Axis(format=',.0f', labelAngle=-45)),
        y=alt.Y('Cost:Q', title='Total annual cost ($)', axis=alt.Axis(format='$,.0f')),
        color=alt.Color('Option:N', scale=alt.Scale(domain=['Optimal', 'Other'], range=['#e45756', '#4c78a8']), legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip('Size:Q', title='Size (sq ft)', format=',.0f'), alt.Tooltip('Cost:Q', title='Annual cost', format='$,.2f')],
    ).properties(height=400)
    st.altair_chart(chart, width='stretch')

with right:
    st.subheader('Monthly space plan (optimal size)')
    space_df = pd.DataFrame(rows, columns=['Month', 'Required area', 'Private area', 'Rental area'])
    space_df['Month'] = space_df['Month'].str.strip()
    long_df = space_df.melt(id_vars='Month', value_vars=['Private area', 'Rental area'], var_name='Space', value_name='Area')
    stacked = alt.Chart(long_df).mark_bar().encode(
        x=alt.X('Month:N', title='Month', sort=list(space_df['Month']), axis=alt.Axis(labelAngle=-45)),
        y=alt.Y('Area:Q', title='Area (sq ft)', axis=alt.Axis(format=',.0f')),
        color=alt.Color('Space:N', scale=alt.Scale(range=['#4c78a8', '#f58518']), legend=alt.Legend(title=None)),
        tooltip=['Month', 'Space', alt.Tooltip('Area:Q', format=',.0f')],
    ).properties(height=400)
    st.altair_chart(stacked, width='stretch')

with st.expander('Monthly space table'):
    st.dataframe(space_df.style.format({c: '{:,.0f}' for c in ['Required area', 'Private area', 'Rental area']}),
                 width='stretch', hide_index=True)
