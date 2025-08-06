# frontend/streamlit_app.py
import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time
import re
import os
import uuid

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")

st.set_page_config(
    page_title="Financial RAG Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        margin-bottom: 2rem;
        border-radius: 10px;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
        margin: 0.5rem 0;
    }
    .chat-message {
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 8px;
    }
    /* User message */
    .user-message {
        background: #e3f2fd;
        color: #222;
        margin-left: 2rem;
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 0.5rem;
        font-weight: 500;
    }

    /* Assistant message */
    .assistant-message {
        background: #23272f;
        color: #f8f8f2;
        margin-right: 2rem;
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 0.5rem;
        font-weight: 500;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }

    /* Chat history container */
    .stMarkdown {
        margin-bottom: 1.5rem;
    }
    .source-card {
        background: #fff3e0;
        padding: 0.8rem;
        margin: 0.3rem 0;
        border-radius: 6px;
        border-left: 3px solid #ff9800;
        font-size: 0.9em;
    }
</style>
""", unsafe_allow_html=True)

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🏦 Financial RAG Assistant</h1>
        <p>Intelligent Analysis of Financial Documents with AI</p>
    </div>
    """, unsafe_allow_html=True)
    # Sidebar
    with st.sidebar:
        st.title("📋 Menu")
        page = st.selectbox(
            "Choose a page:",
            ["🔍 Query Documents", "📤 Upload Documents", "📊 Analytics Dashboard", "🏢 Company Profiles", "⚙️ System Status"]
        )
        st.markdown("---")
        # Sidebar stats with refresh
        if 'sidebar_stats' not in st.session_state:
            st.session_state.sidebar_stats = {}
        def fetch_sidebar_stats():
            try:
                list_response = requests.get(f"{API_BASE_URL}/documents/list")
                stats_response = requests.get(f"{API_BASE_URL}/documents/stats")
                total_documents = 0
                unique_companies = 0
                if list_response.status_code == 200:
                    doc_list = list_response.json()
                    total_documents = len(doc_list)
                if stats_response.status_code == 200:
                    stats = stats_response.json()
                    unique_companies = stats.get("unique_companies", 0)
                return {
                    "total_documents": total_documents,
                    "unique_companies": unique_companies
                }
            except Exception:
                pass
            return {"total_documents": 0, "unique_companies": 0}
        if st.button("🔄 Refresh Stats"):
            st.session_state.sidebar_stats = fetch_sidebar_stats()
        if not st.session_state.sidebar_stats:
            st.session_state.sidebar_stats = fetch_sidebar_stats()
        st.markdown("### 📈 Quick Stats")
        st.metric("Total Documents", st.session_state.sidebar_stats.get("total_documents", 0))
        st.metric("Companies", st.session_state.sidebar_stats.get("unique_companies", 0))
    # Page routing
    if page == "🔍 Query Documents":
        query_page()
    elif page == "📤 Upload Documents":
        upload_page()
    elif page == "📊 Analytics Dashboard":
        analytics_page()
    elif page == "🏢 Company Profiles":
        company_profiles_page()
    elif page == "⚙️ System Status":
        system_status_page()

def query_page():
    st.title("🔍 Financial Document Query")
    
    # Initialize chat history and session management
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    # Initialize session_id for conversation history
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
        st.info("🆕 New conversation session started. Your queries will be remembered for context.")
    
    # Initialize user_id (for demo purposes)
    if "user_id" not in st.session_state:
        st.session_state.user_id = "demo_user"
    
    # Query input
    col1, col2 = st.columns([4, 1])
    
    with col1:
        user_query = st.text_input(
            "Ask anything about your financial documents:",
            placeholder="e.g., What was TechCorp's revenue in 2024?",
            key="query_input"
        )
    
    with col2:
        query_button = st.button("🔍 Ask", type="primary")
    
    # Session info
    with st.expander("ℹ️ Session Info"):
        st.write(f"**Session ID:** {st.session_state.session_id}")
        st.write(f"**User ID:** {st.session_state.user_id}")
        st.write(f"**Conversation turns:** {len(st.session_state.chat_history)}")
        
        if st.button("🔄 Start New Session"):
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.chat_history = []
            st.rerun()
    
    # Advanced filters (collapsible)
    with st.expander("🔧 Advanced Filters"):
        filter_col1, filter_col2, filter_col3 = st.columns(3)
        
        with filter_col1:
            company_filter = st.text_input("Company Name", placeholder="e.g., TechCorp")
            industry_filter = st.selectbox("Industry", ["", "Technology", "Manufacturing", "Financial Services", "Healthcare", "Energy"])
        
        with filter_col2:
            currency_filter = st.selectbox("Currency", ["", "USD", "INR", "EUR", "GBP", "JPY", "CAD"])
            year_filter = st.number_input("Year", min_value=2020, max_value=2025, value=None, step=1)
        
        with filter_col3:
            max_results = st.slider("Max Results", min_value=1, max_value=20, value=5)
            include_metadata = st.checkbox("Include Metadata", value=True)
    
    # Process query
    if query_button and user_query:
        with st.spinner("🤔 Analyzing your query..."):
            # Prepare filters
            filters = {}
            if company_filter:
                filters["company_name"] = company_filter
            if industry_filter:
                filters["industry"] = industry_filter
            if currency_filter:
                filters["currency"] = currency_filter
            if year_filter:
                filters["year"] = int(year_filter)
            
            # Make API request with session info
            try:
                query_data = {
                    "query": user_query,
                    "filters": filters if filters else None,
                    "max_results": max_results,
                    "include_metadata": include_metadata,
                    "user_id": st.session_state.user_id,
                    "session_id": st.session_state.session_id
                }
                
                response = requests.post(f"{API_BASE_URL}/query", json=query_data)
                
                if response.status_code == 200:
                    result = response.json()
                    
                    # Add to chat history
                    st.session_state.chat_history.append({
                        "query": user_query,
                        "response": result,
                        "timestamp": datetime.now()
                    })
                    
                    # Display result
                    display_query_result(result)
                    
                else:
                    st.error(f"Error: {response.status_code} - {response.text}")
                    
            except Exception as e:
                st.error(f"Error connecting to API: {str(e)}")
    
    # Display chat history
    if st.session_state.chat_history:
        st.markdown("### 💬 Chat History")
        
        for i, chat in enumerate(reversed(st.session_state.chat_history[-5:])):  # Show last 5
            with st.container():
                # User message
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>🙋 You:</strong> {chat['query']}
                    <br><small>{chat['timestamp'].strftime('%H:%M:%S')}</small>
                </div>
                """, unsafe_allow_html=True)
                
                # Assistant response
                st.markdown(f"""
                <div class="chat-message assistant-message">
                    <strong>🤖 Assistant:</strong> {chat['response']['answer']}
                    <br><small>Confidence: {chat['response']['confidence_score']:.2f} | Time: {chat['response']['processing_time']:.2f}s</small>
                </div>
                """, unsafe_allow_html=True)
                
                # Show sources if available
                if chat['response'].get('sources'):
                    with st.expander(f"📄 Sources ({len(chat['response']['sources'])})"):
                        for j, source in enumerate(chat['response']['sources']):
                            st.write(f"**Source {j+1}:** {source['source']}")
                            st.write(f"**Relevance:** {source['similarity_score']:.3f}")
                            st.write(f"**Content:** {source['content'][:200]}...")
                            st.write("---")
                
                st.write("---")

def display_query_result(result):
    """Display query result with answer and sources in a beautiful way"""

    st.markdown("### 💡 Answer")
    # Using st.write() along with the legacy serialization in config.toml
    # ensures markdown is rendered correctly without masking numbers.
    st.write(prettify_answer(result["answer"]))

    # Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Confidence Score", f"{result['confidence_score']:.2%}")
    with col2:
        st.metric("Processing Time", f"{result['processing_time']:.2f}s")
    with col3:
        st.metric("Sources Found", len(result["sources"]))

    # Sources
    if result["sources"]:
        st.markdown("### 📚 Sources")
        for i, source in enumerate(result["sources"]):
            with st.expander(f"📄 Source {i+1}: {source['source']} (Score: {source['similarity_score']:.3f})"):
                st.markdown(f"**Content:**\n{source['content']}")
                if source.get("metadata"):
                    st.markdown("**Metadata:**")
                    # Convert all metadata values to strings for Arrow compatibility
                    metadata_str = {k: str(v) for k, v in source["metadata"].items()}
                    metadata_df = pd.DataFrame([metadata_str]).T
                    metadata_df.columns = ["Value"]
                    # Fix: Convert columns to standard dtypes for Arrow compatibility
                    for col in metadata_df.select_dtypes(include=["Int64", "boolean"]).columns:
                        if metadata_df[col].dtype.name == "Int64":
                            metadata_df[col] = metadata_df[col].astype("int")
                        elif metadata_df[col].dtype.name == "boolean":
                            metadata_df[col] = metadata_df[col].astype("bool")
                    st.dataframe(metadata_df)

def upload_page():
    st.title("📤 Upload Financial Documents")
    
    st.markdown("""
    Upload your financial documents to make them available for querying. 
    Supported formats: **PDF**, **Excel**, **Word**, **Text files**.
    """)
    
    # File uploader
    uploaded_files = st.file_uploader(
        "Choose financial documents",
        type=['pdf', 'xlsx', 'xls', 'docx', 'txt'],
        accept_multiple_files=True,
        help="You can upload multiple files at once"
    )
    
    # Upload options
    col1, col2 = st.columns(2)
    with col1:
        use_openai = st.checkbox("Use OpenAI Embeddings", value=True, 
                                help="Better quality but requires API key")
    with col2:
        process_immediately = st.checkbox("Process Immediately", value=True)
    
    # State for document list refresh
    if 'doclist_refresh' not in st.session_state:
        st.session_state.doclist_refresh = 0
    if 'stats_refresh' not in st.session_state:
        st.session_state.stats_refresh = 0
    
    def get_total_docs():
        try:
            resp = requests.get(f"{API_BASE_URL}/documents/stats")
            if resp.status_code == 200:
                stats = resp.json()
                return stats.get("total_chunks", 0)
        except Exception:
            pass
        return 0

    # Upload logic
    if uploaded_files:
        st.markdown(f"### 📋 Selected Files ({len(uploaded_files)})")
        
        for file in uploaded_files:
            st.markdown(f"- **{file.name}** ({file.size:,} bytes)")
        
        if st.button("🚀 Upload Documents", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            successful_uploads = 0
            initial_doc_count = get_total_docs()
            
            for i, file in enumerate(uploaded_files):
                status_text.text(f"Uploading {file.name}...")
                
                try:
                    files = {"file": (file.name, file.read(), file.type)}
                    params = {"use_openai_embeddings": use_openai}
                    
                    response = requests.post(
                        f"{API_BASE_URL}/documents/upload",
                        files=files,
                        params=params
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"✅ {file.name} uploaded successfully!")
                        successful_uploads += 1
                        
                        with st.expander(f"Details for {file.name}"):
                            st.json(result)
                    else:
                        st.error(f"❌ Failed to upload {file.name}: {response.text}")
                        
                except Exception as e:
                    st.error(f"❌ Error uploading {file.name}: {str(e)}")
                
                progress_bar.progress((i + 1) / len(uploaded_files))
            
            status_text.text(f"✅ Upload complete! {successful_uploads}/{len(uploaded_files)} files successful")
            
            if successful_uploads > 0:
                st.balloons()
                # Show spinner and message while polling
                with st.spinner("Processing, please wait... (updating stats)"):
                    import time
                    for _ in range(5):  # Poll every 2 seconds, up to 10 seconds
                        time.sleep(2)
                        new_doc_count = get_total_docs()
                        if new_doc_count > initial_doc_count:
                            break
                st.session_state.doclist_refresh += 1
                st.session_state.stats_refresh += 1
                st.rerun()
            
            # Optionally, display the analytics dashboard inline
            st.markdown("---")
            st.markdown("### 📊 Updated Analytics Dashboard Preview")
            analytics_page()

    # List uploaded documents
    st.markdown("---")
    st.markdown("### 📄 Uploaded Documents")
    def fetch_doc_list():
        try:
            resp = requests.get(f"{API_BASE_URL}/documents/list")
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            st.warning(f"Could not fetch document list: {e}")
        return []
    doc_list = fetch_doc_list()
    if doc_list:
        doc_df = pd.DataFrame(doc_list)
        doc_df['size'] = doc_df['size'].apply(lambda x: f"{x/1024:.1f} KB" if x is not None and x != '' else "N/A")
        
        # Handle upload_date more robustly
        def format_upload_date(date_str):
            if not date_str or date_str == '' or pd.isna(date_str):
                return "N/A"
            try:
                return pd.to_datetime(date_str).strftime('%Y-%m-%d %H:%M')
            except:
                return "N/A"
        
        doc_df['upload_date'] = doc_df['upload_date'].apply(format_upload_date)
        for idx, row in doc_df.iterrows():
            col1, col2, col3, col4 = st.columns([4,2,2,2])
            col1.markdown(f"**{row['filename']}**")
            col2.markdown(f"{row['size']}")
            col3.markdown(f"{row['upload_date']}")
            if col4.button("🗑️ Delete", key=f"delete_{row['document_id']}"):
                initial_doc_count = get_total_docs()
                with st.spinner("Processing, please wait... (updating stats)"):
                    del_resp = requests.delete(f"{API_BASE_URL}/documents/{row['document_id']}")
                    if del_resp.status_code == 200:
                        st.success(f"Deleted {row['filename']}")
                        import time
                        for _ in range(5):  # Poll every 2 seconds, up to 10 seconds
                            time.sleep(2)
                            new_doc_count = get_total_docs()
                            if new_doc_count < initial_doc_count:
                                break
                        st.session_state.doclist_refresh += 1
                        st.session_state.stats_refresh += 1
                        st.rerun()
                    else:
                        try:
                            err_msg = del_resp.json().get('detail', del_resp.text)
                        except Exception:
                            err_msg = del_resp.text
                        st.error(f"Failed to delete {row['filename']}: {err_msg}")
    else:
        st.info("No documents uploaded yet.")
    # Show updated stats and analytics after upload/delete
    if st.session_state.stats_refresh > 0:
        st.markdown("---")
        st.markdown("### 📊 Updated Analytics Dashboard Preview")
        analytics_page()

def analytics_page():
    st.title("📊 Analytics Dashboard")
    # Fetch stats for sidebar metrics (documents, companies)
    try:
        stats_response = requests.get(f"{API_BASE_URL}/documents/stats")
        if stats_response.status_code == 200:
            stats = stats_response.json()
        else:
            stats = {"total_chunks": 0, "unique_companies": 0}
    except Exception:
        stats = {"total_chunks": 0, "unique_companies": 0}

    # KPI Cards
    st.markdown("### 📈 Key Performance Indicators (KPIs)")
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    with kpi_col1:
        st.metric("Total Documents", stats.get("total_chunks", 0))
    with kpi_col2:
        st.metric("Companies", stats.get("unique_companies", 0))
    with kpi_col3:
        st.metric("Industries", len(stats.get("industries", [])))
    with kpi_col4:
        st.metric("Currencies", len(stats.get("currencies", [])))

    st.markdown("---")
    # Fetch financial analytics data
    try:
        resp = requests.get(f"{API_BASE_URL}/analytics/financial_data")
        if resp.status_code != 200 or not resp.json():
            st.info("No analytics data available. Upload a supported PDF to see analytics.")
            return
        data = resp.json()
    except Exception as e:
        st.error(f"Error loading analytics: {e}")
        return

    # Flatten data for DataFrame
    records = []
    for doc in data:
        for company in doc["companies"]:
            cname = company["company_name"]
            industry = company.get("industry", "")
            currency = company.get("currency", "")
            for fin in company["financials"]:
                metric = fin["metric"]
                for year, value in fin["values"].items():
                    records.append({
                        "Company": cname,
                        "Industry": industry,
                        "Currency": currency,
                        "Metric": metric,
                        "Year": int(year),
                        "Value": value
                    })
    if not records:
        st.info("No analytics data available. Upload a supported PDF to see analytics.")
        return
    df = pd.DataFrame(records)
    # Company/year selectors
    st.markdown("#### 🔎 Filter by Company and Year")
    companies = sorted(df["Company"].unique())
    years = sorted(df["Year"].unique())
    sel_col1, sel_col2 = st.columns(2)
    with sel_col1:
        selected_companies = st.multiselect("Select companies:", companies, default=companies)
    with sel_col2:
        selected_years = st.multiselect("Select years:", years, default=years)
    df_filtered = df[df["Company"].isin(selected_companies) & df["Year"].isin(selected_years)]
    st.markdown("---")
    # 1. Multi-line chart: Revenue & Net Income over time
    st.markdown("#### 📈 Revenue & Net Income Over Time (Multi-line Chart)")
    rev_net = df_filtered[df_filtered["Metric"].isin(["Revenue", "Net Income"])]
    if not rev_net.empty:
        fig = px.line(
            rev_net,
            x="Year",
            y="Value",
            color="Company",
            line_dash="Metric",
            markers=True,
            labels={"Value": "Amount", "Year": "Year"},
            title="Revenue & Net Income Over Time"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No Revenue or Net Income data for selected filters.")
    st.markdown("---")
    # 2. Grouped bar: YOY growth rates
    st.markdown("#### 📊 YOY Growth Rates (Grouped Bar Chart)")
    # Calculate YOY growth for Revenue and Net Income
    yoy_records = []
    for company in selected_companies:
        for metric in ["Revenue", "Net Income"]:
            vals = df_filtered[(df_filtered["Company"] == company) & (df_filtered["Metric"] == metric)]
            vals = vals.sort_values("Year")
            prev = None
            for idx, row in vals.iterrows():
                if prev is not None:
                    growth = ((row["Value"] - prev["Value"]) / prev["Value"]) * 100 if prev["Value"] != 0 else None
                    yoy_records.append({
                        "Company": company,
                        "Metric": metric,
                        "Year": row["Year"],
                        "YOY Growth %": growth
                    })
                prev = row
    yoy_df = pd.DataFrame(yoy_records)
    if not yoy_df.empty:
        fig2 = px.bar(
            yoy_df,
            x="Company",
            y="YOY Growth %",
            color="Metric",
            barmode="group",
            facet_col="Year",
            labels={"YOY Growth %": "% Growth"},
            title="YOY Growth Rates by Company and Year"
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No YOY growth data for selected filters.")
    st.markdown("---")
    # Placeholders for other charts remain as before
    st.markdown("#### 💹 Net Profit Margin by Company (Horizontal Bar Chart)")
    st.info("This chart will show net profit margin (%) in 2024 for all companies.")
    st.markdown("---")
    st.markdown("#### 📈 EBITDA Margin Trends (Multi-line/Small Multiples)")
    st.info("This chart will show EBITDA margin (%) for each company, 2022–2024.")
    st.markdown("---")
    st.markdown("#### 🧮 P&L Waterfall (Selected Company & Year)")
    st.info("This waterfall chart will visualize the P&L breakdown for a selected company and year.")
    st.markdown("---")
    st.markdown("#### 🏗️ Expense Breakdown (Stacked Bar)")
    st.info("This stacked bar chart will show Sales & Marketing, R&D, and G&A expenses for each company.")
    st.markdown("---")
    st.markdown("#### 🔬 Margin vs. Growth Scatter (2024)")
    st.info("This scatter plot will show each company’s revenue growth % vs. net profit margin % for 2024.")
    st.markdown("---")
    st.markdown("#### 🔥 Correlation Heatmap of Key Metrics")
    st.info("This heatmap will show correlations between revenue, profit margins, growth, etc. across all companies/years.")
    st.markdown("---")
    st.info("All analytics above use only real-time data from uploaded PDFs. Upload documents to see your analytics here.")

def company_profiles_page():
    st.title("🏢 Company Profiles")
    
    try:
        # Get companies list
        companies_response = requests.get(f"{API_BASE_URL}/companies")
        
        if companies_response.status_code == 200:
            data = companies_response.json()
            companies = data.get("companies", [])
            
            if companies:
                # Company selector
                selected_company = st.selectbox("Select a company:", companies)
                
                if selected_company:
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        # Generate company summary
                        if st.button(f"📊 Generate Summary for {selected_company}", type="primary"):
                            with st.spinner("Generating financial summary..."):
                                try:
                                    summary_response = requests.get(
                                        f"{API_BASE_URL}/companies/{selected_company}/summary"
                                    )
                                    
                                    if summary_response.status_code == 200:
                                        summary_data = summary_response.json()
                                        st.markdown("### 📋 Financial Summary")
                                        st.write(summary_data["summary"])
                                    else:
                                        st.error("Failed to generate summary")
                                        
                                except Exception as e:
                                    st.error(f"Error: {str(e)}")
                    
                    with col2:
                        # Trend analysis
                        st.markdown("### 📈 Trend Analysis")
                        metric = st.selectbox("Select metric:", ["revenue", "profit", "margin"])
                        
                        if st.button("🔍 Analyze Trends"):
                            with st.spinner("Analyzing trends..."):
                                try:
                                    trends_response = requests.get(
                                        f"{API_BASE_URL}/companies/{selected_company}/trends",
                                        params={"metric": metric}
                                    )
                                    
                                    if trends_response.status_code == 200:
                                        trends_data = trends_response.json()
                                        st.write(trends_data["trend_analysis"])
                                    else:
                                        st.error("Failed to analyze trends")
                                        
                                except Exception as e:
                                    st.error(f"Error: {str(e)}")
                
                # Company comparison
                st.markdown("---")
                st.markdown("### 🔄 Company Comparison")
                
                comparison_companies = st.multiselect(
                    "Select companies to compare:",
                    companies,
                    max_selections=5
                )
                
                comparison_metric = st.selectbox(
                    "Comparison metric:",
                    ["revenue", "profit", "margin", "growth"]
                )
                
                if len(comparison_companies) >= 2:
                    if st.button("🔍 Compare Companies"):
                        with st.spinner("Comparing companies..."):
                            try:
                                comparison_data = {
                                    "companies": comparison_companies,
                                    "metric": comparison_metric
                                }
                                
                                comparison_response = requests.post(
                                    f"{API_BASE_URL}/companies/compare",
                                    json=comparison_data
                                )
                                
                                if comparison_response.status_code == 200:
                                    result = comparison_response.json()
                                    st.markdown("### 📊 Comparison Results")
                                    st.write(result["comparison"])
                                else:
                                    st.error("Failed to compare companies")
                                    
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
            else:
                st.info("No companies found. Upload some financial documents first!")
                
        else:
            st.error("Failed to load companies data")
            
    except Exception as e:
        st.error(f"Error loading company profiles: {str(e)}")

def system_status_page():
    st.title("⚙️ System Status")
    
    # Health check
    if st.button("🔄 Refresh Status", type="primary"):
        with st.spinner("Checking system health..."):
            try:
                health_response = requests.get(f"{API_BASE_URL}/health")
                
                if health_response.status_code == 200:
                    health_data = health_response.json()
                    
                    # Overall status
                    status = health_data["status"]
                    if status == "healthy":
                        st.success(f"✅ System Status: {status.upper()}")
                    elif status == "degraded":
                        st.warning(f"⚠️ System Status: {status.upper()}")
                    else:
                        st.error(f"❌ System Status: {status.upper()}")
                    
                    # Services status
                    st.markdown("### 🔧 Services Status")
                    services = health_data.get("services", {})
                    
                    for service, status in services.items():
                        if status == "healthy":
                            st.success(f"✅ {service}: {status}")
                        else:
                            st.error(f"❌ {service}: {status}")
                    
                    # System info
                    st.markdown("### ℹ️ System Information")
                    info_col1, info_col2 = st.columns(2)
                    
                    with info_col1:
                        st.write(f"**Version:** {health_data.get('version', 'Unknown')}")
                        st.write(f"**Timestamp:** {health_data.get('timestamp', 'Unknown')}")
                    
                    with info_col2:
                        # API endpoints test
                        st.markdown("#### 🔍 API Endpoints Test")
                        endpoints = [
                            "/health",
                            "/documents/stats",
                            "/companies",
                            "/metrics/financial-keywords"
                        ]
                        
                        for endpoint in endpoints:
                            try:
                                test_response = requests.get(f"{API_BASE_URL}{endpoint}")
                                if test_response.status_code == 200:
                                    st.success(f"✅ {endpoint}")
                                else:
                                    st.error(f"❌ {endpoint} ({test_response.status_code})")
                            except:
                                st.error(f"❌ {endpoint} (Connection failed)")
                    
                else:
                    st.error(f"Health check failed: {health_response.status_code}")
                    
            except Exception as e:
                st.error(f"Cannot connect to API: {str(e)}")
    
    # Configuration info
    st.markdown("### ⚙️ Configuration")
    st.code(f"""
API Base URL: {API_BASE_URL}
Streamlit Version: {st.__version__}
    """)

def prettify_answer(text):
    # Add two newlines after periods for better paragraph separation.
    text = re.sub(r'(?<!\n)\.(\s)', r'.\n\n', text)
    
    # Italicize key financial terms for emphasis.
    text = re.sub(r'\b(revenue|profit|loss|margin|EBITDA|EBIT|growth|trend|increase|decrease)\b', r'*\1*', text, flags=re.IGNORECASE)

    # THE FIX: Insert a zero-width space after commas within numbers to prevent
    # Streamlit from incorrectly masking them as '****'. This is a robust
    # workaround for when the config.toml setting fails to take effect.
    text = re.sub(r'(?<=\d),(?=\d)', ',\u200B', text)
    
    return text

if __name__ == "__main__":
    main()