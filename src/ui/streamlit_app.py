"""
Feedback Analysis System - Streamlit UI
=======================================
Interactive web interface for the Intelligent User Feedback Analysis System.

Features:
- Dashboard: Overview of processed feedback and generated tickets
- Configuration Panel: Adjust classification thresholds and priorities
- Manual Override: Edit or approve generated tickets
- Analytics: Processing statistics and performance metrics
"""

import os
import sys
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path

import streamlit as st

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.feedback_agents import FeedbackAnalysisCrew, Ticket
from providers.llm_provider import LLMProviderFactory, ProviderType

# Page configuration
st.set_page_config(
    page_title="Feedback Analysis System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
    }
    .status-badge {
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        font-size: 0.85rem;
        font-weight: 500;
    }
    .status-open { background-color: #ff6b6b; color: white; }
    .status-reviewed { background-color: #4ecdc4; color: white; }
    .priority-critical { background-color: #ff4757; color: white; }
    .priority-high { background-color: #ff6348; color: white; }
    .priority-medium { background-color: #ffa502; color: black; }
    .priority-low { background-color: #2ed573; color: white; }
    .category-bug { background-color: #ff6b81; color: white; }
    .category-feature { background-color: #3742fa; color: white; }
    .category-praise { background-color: #2ed573; color: white; }
    .category-complaint { background-color: #ffa502; color: black; }
    .category-spam { background-color: #747d8c; color: white; }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'crew' not in st.session_state:
    st.session_state.crew = None
if 'processing_results' not in st.session_state:
    st.session_state.processing_results = None
if 'tickets' not in st.session_state:
    st.session_state.tickets = None
if 'config' not in st.session_state:
    st.session_state.config = {
        'provider': 'ollama',
        'model': 'llama3.2',
        'temperature': 0.7,
        'max_tokens': 2048,
        'classification_threshold': 0.7,
        'auto_review': False
    }

# Auto-load tickets from disk if not in session state
if st.session_state.tickets is None:
    base_dir = Path(__file__).parent.parent.parent
    tickets_path = base_dir / "data" / "output" / "generated_tickets.csv"
    if tickets_path.exists():
        try:
            df = pd.read_csv(tickets_path)
            st.session_state.tickets = df.to_dict('records')
        except Exception:
            pass  # Ignore load errors


def render_header():
    """Render the main header."""
    st.markdown('<p class="main-header">🤖 Intelligent Feedback Analysis System</p>', 
                unsafe_allow_html=True)
    st.markdown("""
    **Multi-Agent AI System** for automated user feedback analysis and ticket generation.
    Powered by CrewAI with support for multiple LLM providers.
    """)


def render_sidebar():
    """Render the sidebar with configuration options."""
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # LLM Provider Selection
        st.subheader("LLM Provider")
        providers = LLMProviderFactory.get_available_providers()
        selected_provider = st.selectbox(
            "Select Provider",
            providers,
            index=providers.index(st.session_state.config['provider']) 
            if st.session_state.config['provider'] in providers else 0
        )
        
        # Provider-specific settings
        if selected_provider == 'gemini':
            model = st.text_input("Model", value="gemini-1.5-flash")
            api_key = st.text_input("API Key", type="password", 
                                   value=os.getenv("GEMINI_API_KEY", ""))
        elif selected_provider == 'gpt':
            model = st.text_input("Model", value="gpt-4o-mini")
            api_key = st.text_input("API Key", type="password",
                                   value=os.getenv("OPENAI_API_KEY", ""))
        elif selected_provider == 'ollama':
            model = st.text_input("Model", value="llama3.2")
            base_url = st.text_input("Base URL", value="http://localhost:11434")
            api_key = None
        elif selected_provider == 'lm_studio':
            model = st.text_input("Model", value="local-model")
            base_url = st.text_input("Base URL", value="http://localhost:1234/v1")
            api_key = None
        
        # General settings
        st.subheader("Model Parameters")
        temperature = st.slider("Temperature", 0.0, 1.0, 
                               st.session_state.config['temperature'])
        max_tokens = st.slider("Max Tokens", 256, 4096, 
                              st.session_state.config['max_tokens'], 256)
        
        # Classification settings
        st.subheader("Classification Settings")
        threshold = st.slider("Confidence Threshold", 0.0, 1.0, 
                             st.session_state.config['classification_threshold'])
        auto_review = st.checkbox("Auto-review tickets", 
                                 value=st.session_state.config['auto_review'])
        
        # Save configuration
        if st.button("💾 Save Configuration"):
            st.session_state.config.update({
                'provider': selected_provider,
                'model': model,
                'temperature': temperature,
                'max_tokens': max_tokens,
                'classification_threshold': threshold,
                'auto_review': auto_review
            })
            
            # Set environment variables
            os.environ["LLM_PROVIDER"] = selected_provider
            os.environ["LLM_MODEL"] = model
            os.environ["LLM_TEMPERATURE"] = str(temperature)
            os.environ["LLM_MAX_TOKENS"] = str(max_tokens)
            if api_key:
                os.environ[f"{selected_provider.upper()}_API_KEY"] = api_key
            
            st.success("Configuration saved!")
        
        st.markdown("---")
        st.markdown("### 📊 System Status")
        
        # Check provider health
        try:
            from providers.llm_provider import get_llm
            llm = get_llm(selected_provider)
            st.success(f"✅ {selected_provider.title()} provider ready")
        except Exception as e:
            st.error(f"❌ {selected_provider.title()} provider error: {str(e)[:50]}")


def render_dashboard():
    """Render the main dashboard."""
    st.header("📊 Dashboard")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.session_state.tickets is not None:
            total = len(st.session_state.tickets)
        else:
            total = 0
        st.metric("Total Tickets", total)
    
    with col2:
        if st.session_state.tickets is not None:
            reviewed = sum(1 for t in st.session_state.tickets if t.get('reviewed', False))
        else:
            reviewed = 0
        st.metric("Reviewed", reviewed)
    
    with col3:
        if st.session_state.tickets is not None:
            critical = sum(1 for t in st.session_state.tickets 
                         if t.get('priority') == 'Critical')
        else:
            critical = 0
        st.metric("Critical Priority", critical)
    
    with col4:
        if st.session_state.processing_results:
            duration = st.session_state.processing_results.get('duration_seconds', 0)
        else:
            duration = 0
        st.metric("Last Process Duration", f"{duration:.1f}s")
    
    # Charts
    if st.session_state.tickets is not None and len(st.session_state.tickets) > 0:
        df = pd.DataFrame(st.session_state.tickets)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Tickets by Category")
            if 'category' in df.columns:
                cat_counts = df['category'].value_counts()
                fig = px.pie(values=cat_counts.values, names=cat_counts.index,
                           color=cat_counts.index,
                           color_discrete_map={
                               'Bug': '#ff6b81',
                               'Feature Request': '#3742fa',
                               'Praise': '#2ed573',
                               'Complaint': '#ffa502',
                               'Spam': '#747d8c'
                           })
                fig.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Tickets by Priority")
            if 'priority' in df.columns:
                priority_order = ['Critical', 'High', 'Medium', 'Low']
                priority_counts = df['priority'].value_counts()
                # Reindex to maintain order
                priority_counts = priority_counts.reindex(
                    [p for p in priority_order if p in priority_counts.index]
                )
                fig = px.bar(x=priority_counts.index, y=priority_counts.values,
                           color=priority_counts.index,
                           color_discrete_map={
                               'Critical': '#ff4757',
                               'High': '#ff6348',
                               'Medium': '#ffa502',
                               'Low': '#2ed573'
                           })
                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("👈 Process feedback data to see analytics")
    
    # Recent tickets
    st.subheader("Recent Tickets")
    if st.session_state.tickets is not None and len(st.session_state.tickets) > 0:
        df = pd.DataFrame(st.session_state.tickets)
        display_df = df[['ticket_id', 'title', 'category', 'priority', 'status', 'created_at']].head(10)
        st.dataframe(display_df, use_container_width=True)
    else:
        st.info("No tickets generated yet. Start processing to generate tickets.")


def render_processing():
    """Render the processing interface."""
    st.header("🔄 Process Feedback")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Input Files")
        
        # File paths
        base_dir = Path(__file__).parent.parent.parent  # Only 3 .parent calls
        input_dir = base_dir / "data" / "input"
        output_dir = base_dir / "data" / "output"
        
        app_reviews_path = st.text_input(
            "App Reviews CSV",
            value=str(input_dir / "app_store_reviews.csv")
        )
        
        support_emails_path = st.text_input(
            "Support Emails CSV",
            value=str(input_dir / "support_emails.csv")
        )
        
        output_path = st.text_input(
            "Output Directory",
            value=str(output_dir)
        )
    
    with col2:
        st.subheader("Processing Options")
        
        batch_size = st.slider("Batch Size", 1, 10, 5,
                              help="Number of items to process in each batch")
        
        save_intermediate = st.checkbox("Save intermediate results", value=True)
        
        st.markdown("---")
        
        st.markdown("""
        **Processing Pipeline:**
        1. 📖 Read CSV files
        2. 🏷️ Classify feedback
        3. 🐛 Analyze bugs
        4. ✨ Extract features
        5. 🎫 Create tickets
        6. ✅ Quality review
        """)
    
    # Process button
    if st.button("🚀 Start Processing", type="primary", use_container_width=True):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        try:
            # Initialize crew
            status_text.text("Initializing agents...")
            progress_bar.progress(10)
            
            crew = FeedbackAnalysisCrew()
            st.session_state.crew = crew
            
            # Process feedback
            status_text.text("Processing feedback data...")
            progress_bar.progress(30)
            
            results = crew.process_feedback(
                app_reviews_path=app_reviews_path,
                support_emails_path=support_emails_path,
                output_dir=output_path
            )
            
            st.session_state.processing_results = results
            
            progress_bar.progress(80)
            status_text.text("Finalizing...")
            
            # Load generated tickets
            tickets_path = os.path.join(output_path, "generated_tickets.csv")
            if os.path.exists(tickets_path):
                df = pd.read_csv(tickets_path)
                st.session_state.tickets = df.to_dict('records')
            
            progress_bar.progress(100)
            status_text.text("Complete!")
            
            st.success(f"✅ Processing complete! Generated {results.get('total_tickets', 0)} tickets in {results.get('duration_seconds', 0):.2f} seconds")
            
            # Show results
            with st.expander("View Processing Results"):
                st.json(results)
                
        except Exception as e:
            st.error(f"❌ Processing failed: {str(e)}")
            import traceback
            st.code(traceback.format_exc())


def render_ticket_management():
    """Render the ticket management interface."""
    st.header("🎫 Ticket Management")
    
    if st.session_state.tickets is None or len(st.session_state.tickets) == 0:
        st.info("No tickets available. Process feedback first.")
        return
    
    df = pd.DataFrame(st.session_state.tickets)
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        category_filter = st.multiselect(
            "Filter by Category",
            options=df['category'].unique() if 'category' in df.columns else [],
            default=[]
        )
    
    with col2:
        priority_filter = st.multiselect(
            "Filter by Priority",
            options=df['priority'].unique() if 'priority' in df.columns else [],
            default=[]
        )
    
    with col3:
        status_filter = st.multiselect(
            "Filter by Status",
            options=df['status'].unique() if 'status' in df.columns else [],
            default=[]
        )
    
    # Apply filters
    filtered_df = df.copy()
    if category_filter:
        filtered_df = filtered_df[filtered_df['category'].isin(category_filter)]
    if priority_filter:
        filtered_df = filtered_df[filtered_df['priority'].isin(priority_filter)]
    if status_filter:
        filtered_df = filtered_df[filtered_df['status'].isin(status_filter)]
    
    # Display tickets
    st.subheader(f"Tickets ({len(filtered_df)} of {len(df)})")
    
    for idx, ticket in filtered_df.iterrows():
        with st.expander(f"🎫 {ticket.get('ticket_id', 'Unknown')} - {ticket.get('title', 'Untitled')[:60]}..."):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.markdown(f"**Title:** {ticket.get('title', 'N/A')}")
                desc = str(ticket.get('description', 'N/A') or 'N/A')
                st.markdown(f"**Description:** {desc[:200]}...")
                tech_details = str(ticket.get('technical_details', 'N/A') or 'N/A')
                st.markdown(f"**Technical Details:** {tech_details[:150]}...")
            
            with col2:
                category = ticket.get('category', 'Unknown')
                priority = ticket.get('priority', 'Unknown')
                
                st.markdown(f"**Category:** `{category}`")
                st.markdown(f"**Priority:** `{priority}`")
                st.markdown(f"**Status:** {ticket.get('status', 'N/A')}")
            
            with col3:
                # Edit buttons
                if st.button("✏️ Edit", key=f"edit_{idx}"):
                    st.session_state[f"editing_{idx}"] = True
                
                if st.button("✅ Approve", key=f"approve_{idx}"):
                    ticket['reviewed'] = True
                    ticket['status'] = 'approved'
                    st.success("Ticket approved!")
                
                if st.button("❌ Reject", key=f"reject_{idx}"):
                    ticket['reviewed'] = True
                    ticket['status'] = 'rejected'
                    st.warning("Ticket rejected!")
            
            # Edit form
            if st.session_state.get(f"editing_{idx}", False):
                with st.form(f"edit_form_{idx}"):
                    new_title = st.text_input("Title", value=ticket.get('title', ''))
                    new_category = st.selectbox(
                        "Category",
                        ['Bug', 'Feature Request', 'Praise', 'Complaint', 'Spam'],
                        index=['Bug', 'Feature Request', 'Praise', 'Complaint', 'Spam'].index(
                            ticket.get('category', 'Bug')
                        ) if ticket.get('category') in ['Bug', 'Feature Request', 'Praise', 'Complaint', 'Spam'] else 0
                    )
                    new_priority = st.selectbox(
                        "Priority",
                        ['Critical', 'High', 'Medium', 'Low'],
                        index=['Critical', 'High', 'Medium', 'Low'].index(
                            ticket.get('priority', 'Medium')
                        ) if ticket.get('priority') in ['Critical', 'High', 'Medium', 'Low'] else 2
                    )
                    
                    if st.form_submit_button("💾 Save Changes"):
                        ticket['title'] = new_title
                        ticket['category'] = new_category
                        ticket['priority'] = new_priority
                        ticket['reviewed'] = True
                        st.session_state[f"editing_{idx}"] = False
                        st.success("Changes saved!")
                        st.rerun()


def render_analytics():
    """Render the analytics dashboard."""
    st.header("📈 Analytics")
    
    if st.session_state.tickets is None or len(st.session_state.tickets) == 0:
        st.info("No data available for analytics. Process feedback first.")
        return
    
    df = pd.DataFrame(st.session_state.tickets)
    
    # Time series (if created_at exists)
    if 'created_at' in df.columns:
        st.subheader("Ticket Creation Timeline")
        df['created_at'] = pd.to_datetime(df['created_at'])
        timeline = df.groupby(df['created_at'].dt.date).size().reset_index(name='count')
        fig = px.line(timeline, x='created_at', y='count', markers=True)
        st.plotly_chart(fig, use_container_width=True)
    
    # Category distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Category Breakdown")
        if 'category' in df.columns:
            cat_data = df['category'].value_counts().reset_index()
            cat_data.columns = ['Category', 'Count']
            fig = px.bar(cat_data, x='Category', y='Count', color='Category')
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Priority Distribution")
        if 'priority' in df.columns:
            priority_data = df['priority'].value_counts().reset_index()
            priority_data.columns = ['Priority', 'Count']
            fig = px.bar(priority_data, x='Priority', y='Count', color='Priority')
            st.plotly_chart(fig, use_container_width=True)
    
    # Source analysis
    st.subheader("Feedback Source Analysis")
    if 'source_type' in df.columns:
        source_data = df['source_type'].value_counts().reset_index()
        source_data.columns = ['Source', 'Count']
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.pie(source_data, values='Count', names='Source',
                        title='Tickets by Source Type')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Cross-tabulation
            if 'category' in df.columns:
                cross_tab = pd.crosstab(df['source_type'], df['category'])
                fig = px.imshow(cross_tab, text_auto=True, aspect='auto',
                              title='Source vs Category Heatmap')
                st.plotly_chart(fig, use_container_width=True)
    
    # Processing metrics
    if st.session_state.processing_results:
        st.subheader("Processing Metrics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            total_feedback = st.session_state.processing_results.get('total_feedback', 0)
            total_tickets = st.session_state.processing_results.get('total_tickets', 0)
            conversion_rate = (total_tickets / total_feedback * 100) if total_feedback > 0 else 0
            st.metric("Conversion Rate", f"{conversion_rate:.1f}%")
        
        with col2:
            duration = st.session_state.processing_results.get('duration_seconds', 0)
            avg_time = (duration / total_feedback) if total_feedback > 0 else 0
            st.metric("Avg Time per Item", f"{avg_time:.2f}s")
        
        with col3:
            st.metric("Total Feedback", total_feedback)


def render_data_viewer():
    """Render the raw data viewer."""
    st.header("📁 Data Viewer")
    
    tab1, tab2, tab3 = st.tabs(["Input Data", "Generated Tickets", "Processing Log"])
    
    with tab1:
        st.subheader("Input Feedback Data")
        
        base_dir = Path(__file__).parent.parent.parent  # Fixed: was 4 parents, now 3
        input_dir = base_dir / "data" / "input"
        
        input_file = st.selectbox(
            "Select Input File",
            ["app_store_reviews.csv", "support_emails.csv", "expected_classifications.csv"]
        )
        
        file_path = input_dir / input_file
        if file_path.exists():
            df = pd.read_csv(file_path)
            st.dataframe(df, use_container_width=True)
            
            st.download_button(
                "Download CSV",
                df.to_csv(index=False),
                file_name=input_file,
                mime="text/csv"
            )
        else:
            st.error(f"File not found: {file_path}")
    
    with tab2:
        st.subheader("Generated Tickets")
        # Try loading from disk if not in session state
        tickets_to_show = st.session_state.tickets
        if tickets_to_show is None:
            tickets_path = base_dir / "data" / "output" / "generated_tickets.csv"
            if tickets_path.exists():
                try:
                    df = pd.read_csv(tickets_path)
                    tickets_to_show = df.to_dict('records')
                    st.session_state.tickets = tickets_to_show
                except Exception as e:
                    st.error(f"Error loading tickets: {e}")
        
        if tickets_to_show is not None and len(tickets_to_show) > 0:
            df = pd.DataFrame(tickets_to_show)
            st.dataframe(df, use_container_width=True)
            
            st.download_button(
                "Download Tickets CSV",
                df.to_csv(index=False),
                file_name="generated_tickets.csv",
                mime="text/csv"
            )
        else:
            st.info("No tickets generated yet.")
    
    with tab3:
        st.subheader("Processing Log")
        # Try loading from disk if not in session state
        log_to_show = st.session_state.processing_results
        if log_to_show is None:
            log_path = base_dir / "data" / "output" / "processing_log.csv"
            if log_path.exists():
                try:
                    log_df = pd.read_csv(log_path)
                    st.dataframe(log_df, use_container_width=True)
                except Exception as e:
                    st.error(f"Error loading processing log: {e}")
            else:
                st.info("No processing log available.")
        else:
            st.json(log_to_show)


def main():
    """Main application entry point."""
    render_header()
    render_sidebar()
    
    # Main tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Dashboard",
        "🔄 Process",
        "🎫 Tickets",
        "📈 Analytics",
        "📁 Data"
    ])
    
    with tab1:
        render_dashboard()
    
    with tab2:
        render_processing()
    
    with tab3:
        render_ticket_management()
    
    with tab4:
        render_analytics()
    
    with tab5:
        render_data_viewer()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>Intelligent Feedback Analysis System | Built with CrewAI & Streamlit</p>
        <p>Multi-Provider LLM Support: Gemini | GPT | Ollama | LM Studio</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
