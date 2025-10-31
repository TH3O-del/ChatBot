import streamlit as st
from datetime import datetime
from PIL import Image
import time
import os
import base64
from io import BytesIO
import threading

# =========================
# PAGE CONFIGURATION
# =========================
LOGO_PATH = "C:/Users/user/Documents/Assessment Folder/microserve/IMG_20211125_113224.png"
if os.path.exists(LOGO_PATH):
    logo = Image.open(LOGO_PATH)
else:
    logo = None
logo_url = "https://upload.wikimedia.org/wikipedia/commons/0/08/Micro_Serve_logo.png"

st.set_page_config(
    page_title="Microserve AI Assistant",
    page_icon=None,
    layout="centered"
)

# =========================
# DOCUMENT PATHS
# =========================
LOGO_PATH = "assets/logo.png"
COMPANY_DOCS_PATH = "docs/company_docs"  
CATALOGUE_DOCS_PATH = "docs/catalogue"
# =========================
# SESSION STATE
# =========================
if "messages" not in st.session_state:
    st.session_state["messages"] = []
if "user_input" not in st.session_state:
    st.session_state["user_input"] = ""
if "conversation_context" not in st.session_state:
    st.session_state["conversation_context"] = {
        "last_topic": None,
        "user_interests": []
    }
if "documents_loaded" not in st.session_state:
    st.session_state["documents_loaded"] = False
if "document_cache" not in st.session_state:
    st.session_state["document_cache"] = {}
if "loading_started" not in st.session_state:
    st.session_state["loading_started"] = False

# =========================
# HELPER FUNCTIONS
# =========================
def logo_to_base64(image):
    """Convert PIL Image to base64 string"""
    buffered = BytesIO()
    image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

def read_docx_simple(file_path):
    """
    Simple .docx reader using python-docx
    Extracts text from paragraphs and tables
    """
    try:
        import docx
        doc = docx.Document(file_path)
        content = []
        
        # Extract text from paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                content.append(paragraph.text.strip())
        
        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        content.append(cell.text.strip())
        
        return "\n".join(content)
    except ImportError:
        return f"Document: {os.path.basename(file_path)} (install python-docx to read content)"
    except Exception as e:
        return f"Document: {os.path.basename(file_path)} (error reading: {str(e)})"

def load_documents_background():
    """Load documents in background thread"""
    try:
        document_content = {}
        loaded_count = 0
        
        # Load company documents
        if os.path.exists(COMPANY_DOCS_PATH):
            for filename in os.listdir(COMPANY_DOCS_PATH):
                file_path = os.path.join(COMPANY_DOCS_PATH, filename)
                
                if filename.endswith('.docx'):
                    content = read_docx_simple(file_path)
                    if content and "error reading" not in content.lower():
                        document_content[f"company_{filename}"] = content
                        loaded_count += 1
                
                elif filename.endswith('.txt'):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            document_content[f"company_{filename}"] = content
                            loaded_count += 1
                    except Exception:
                        pass
        
        # Load catalogue documents
        if os.path.exists(CATALOGUE_DOCS_PATH):
            for filename in os.listdir(CATALOGUE_DOCS_PATH):
                file_path = os.path.join(CATALOGUE_DOCS_PATH, filename)
                
                if filename.endswith('.docx'):
                    content = read_docx_simple(file_path)
                    if content and "error reading" not in content.lower():
                        document_content[f"catalogue_{filename}"] = content
                        loaded_count += 1
                
                elif filename.endswith('.txt'):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            document_content[f"catalogue_{filename}"] = content
                            loaded_count += 1
                    except Exception:
                        pass
        
        # Update session state
        st.session_state["document_cache"] = document_content
        st.session_state["documents_loaded"] = True
        
    except Exception:
        # Silently fail - we'll use fallback responses
        pass

def start_background_loading():
    """Start document loading in background thread"""
    if not st.session_state["loading_started"]:
        thread = threading.Thread(target=load_documents_background)
        thread.daemon = True
        thread.start()
        st.session_state["loading_started"] = True

def debug_document_search(query):
    """Debug function to see what documents are available"""
    if not st.session_state["document_cache"]:
        return "No documents loaded in cache"
    
    doc_info = []
    for doc_name, content in st.session_state["document_cache"].items():
        doc_info.append(f"Document: {doc_name}, Length: {len(content)} chars")
        if "price" in query.lower() or "cost" in query.lower():
            # Show if pricing content exists
            if any(term in content.lower() for term in ["price", "cost", "$", "usd", "fee"]):
                doc_info.append(f"  - Contains pricing info")
    
    return "\n".join(doc_info)

def simple_document_search(query, context_type=None):
    """Improved keyword-based document search with better matching"""
    if not st.session_state["document_cache"]:
        return None
    
    query_terms = query.lower().split()
    relevant_content = []
    
    # Enhanced search terms for better matching
    search_terms = []
    for term in query_terms:
        if len(term) > 2:  # Only use meaningful terms
            search_terms.append(term)
    
    # If no good search terms, return None
    if not search_terms:
        return None
    
    for doc_name, content in st.session_state["document_cache"].items():
        content_lower = content.lower()
        
        # Check for matches - more sophisticated matching
        matches = 0
        for term in search_terms:
            # Check for exact matches and partial matches
            if term in content_lower:
                matches += 1
            # Also check for related terms
            elif any(related in content_lower for related in [term + "s", term + "ing", term[:-1] if term.endswith('s') else ""]):
                matches += 0.5  # Partial match
        
        # Lower threshold for pricing-related queries
        if "price" in query.lower() or "cost" in query.lower() or "pricelist" in query.lower():
            min_matches = 0.5  # Lower threshold for pricing queries
        else:
            min_matches = 1
        
        if matches >= min_matches:
            # Extract multiple relevant snippets
            snippets = []
            for term in search_terms:
                if term in content_lower:
                    # Find all occurrences of this term
                    start_idx = 0
                    for _ in range(3):  # Get up to 3 snippets per term
                        found_idx = content_lower.find(term, start_idx)
                        if found_idx == -1:
                            break
                        
                        # Extract context around the match
                        snippet_start = max(0, found_idx - 150)
                        snippet_end = min(len(content), found_idx + 300)
                        snippet = content[snippet_start:snippet_end].strip()
                        
                        # Clean up the snippet
                        if snippet and snippet not in snippets:
                            if snippet_start > 0:
                                snippet = "..." + snippet
                            if snippet_end < len(content):
                                snippet = snippet + "..."
                            snippets.append(snippet)
                        
                        start_idx = found_idx + 1
            
            # Add unique snippets to relevant content
            for snippet in snippets[:4]:  # Limit to 4 snippets
                if snippet not in relevant_content:
                    relevant_content.append(snippet)
    
    if relevant_content:
        # Combine and limit length
        combined = "\n\n".join(relevant_content[:4])  # Take top 4 snippets
        if len(combined) > 1000:  # Increased limit for pricing info
            combined = combined[:1000] + "..."
        return combined
    
    return None

def query_documents(user_query, context_type=None):
    """
    Query documents with fallback to simple search
    """
    try:
        # Try simple document search first
        doc_info = simple_document_search(user_query, context_type)
        
        # DEBUG: Uncomment the next line to see what documents are available
        # print(f"DEBUG: Query: '{user_query}', Found: {bool(doc_info)}")
        # print(debug_document_search(user_query))
        
        if doc_info:
            return f"Based on our company documentation:\n\n{doc_info}"
        else:
            return None
                
    except Exception as e:
        return None

# =========================
# START BACKGROUND LOADING
# =========================
start_background_loading()

# =========================
# IMPROVED RESPONSE GENERATION WITH BETTER FALLBACKS
# =========================
def generate_enhanced_response(user_message):
    """
    Combine document knowledge with conversational AI
    """
    user_message_lower = user_message.lower().strip()
    current_context = st.session_state["conversation_context"]
    
    # First, try document search for any query
    doc_info = query_documents(user_message)
    if doc_info:
        return doc_info
    
    # Small talk and greetings
    if any(word in user_message_lower for word in ["hi", "hello", "hey", "hola", "greetings"]):
        if "just" in user_message_lower or "only" in user_message_lower or "say" in user_message_lower:
            current_context["last_topic"] = "greeting"
            return "Hi there! 👋 Thanks for stopping by. Is there anything I can help you with today?"
        else:
            current_context["last_topic"] = "greeting"
            return "Hello! 👋 Welcome to Microserve. I'm here to help with IT services, support, and solutions. What can I assist you with today?"
    
    # Farewells
    if any(word in user_message_lower for word in ["bye", "goodbye", "see you", "thanks", "thank you"]):
        current_context["last_topic"] = "farewell"
        return "You're welcome! Feel free to reach out if you need any IT support. Have a great day! 🚀"
    
    # About Microserve - CRITICAL FIX: Handle "whats microserve" and similar questions
    if any(phrase in user_message_lower for phrase in ["what is microserve", "what's microserve", "tell me about microserve", "who is microserve", "about microserve"]):
        current_context["last_topic"] = "about"
        return """**Microserve** is a leading IT services and solutions provider specializing in comprehensive technology services for businesses. We help organizations leverage technology to achieve their business goals through:

🏢 **Who We Are**: A trusted IT partner with expertise in delivering end-to-end technology solutions
💼 **What We Do**: Provide IT consulting, infrastructure support, cloud services, cybersecurity, and managed IT solutions
🎯 **Our Mission**: To empower businesses with reliable, scalable, and secure technology solutions
🌍 **Our Focus**: Helping companies optimize their IT infrastructure and drive digital transformation

We work with businesses of all sizes to ensure their technology supports their growth and success."""

    # Everything we offer - CRITICAL FIX: Handle "everything you offer" 
    if any(phrase in user_message_lower for phrase in ["everything you offer", "all services", "all products", "what all do you offer", "complete offerings"]):
        current_context["last_topic"] = "everything"
        return """**Here's everything Microserve offers:**

🛠️ **IT Services & Consulting**:
• IT Strategy & Digital Transformation
• Infrastructure Design & Implementation
• Network Setup & Management
• Cloud Migration & Management
• Cybersecurity & Data Protection
• Software Development & Custom Solutions
• IT Project Management

💻 **Products & Solutions**:
• Enterprise Hardware (Servers, Workstations, Networking)
• Business Software & Applications
• Cloud Solutions (Microsoft 365, Azure, Backup)
• Security Products (Firewalls, Antivirus, VPN)
• Managed IT Services

🔧 **Support & Maintenance**:
• 24/7 Technical Support
• Remote & On-site Assistance
• Proactive Monitoring
• Backup & Disaster Recovery
• IT Maintenance & Updates

📞 **Contact & Consultation**:
• Free IT Assessments
• Customized Solutions
• Ongoing Support & Maintenance

Is there any specific area you'd like more details about?"""

    # Services inquiry
    if any(phrase in user_message_lower for phrase in ["services", "what do you offer", "what can you do", "offerings", "what services"]):
        current_context["last_topic"] = "services"
        if "services" not in current_context["user_interests"]:
            current_context["user_interests"].append("services")
        
        return """**Our IT Services Include:**

🔍 **IT Consulting & Strategy**
- Technology planning and digital transformation
- IT infrastructure assessment and optimization
- Business process automation

🖥️ **Infrastructure & Network Support**
- Server setup and management
- Network design and implementation
- Hardware procurement and setup

☁️ **Cloud Services**
- Cloud migration and deployment
- Microsoft 365 and Azure solutions
- Cloud backup and disaster recovery

🛡️ **Cybersecurity**
- Security assessments and audits
- Firewall and network protection
- Data protection and compliance

💻 **Software Development**
- Custom business applications
- Web and mobile app development
- System integration

🔧 **Managed IT Services**
- 24/7 monitoring and support
- Proactive maintenance
- Help desk services

Which service interests you the most?"""
    
    # Products inquiry
    if any(phrase in user_message_lower for phrase in ["products", "solutions", "technologies", "tools", "software", "hardware", "what products", "catalogue"]):
        current_context["last_topic"] = "products"
        if "products" not in current_context["user_interests"]:
            current_context["user_interests"].append("products")
        
        return """**Our Product Portfolio:**

🖥️ **Hardware Solutions**
- Enterprise servers and storage
- Workstations and laptops
- Networking equipment
- Printers and peripherals

💼 **Software & Applications**
- Business productivity suites
- Security and antivirus software
- Custom software solutions
- Cloud applications

☁️ **Cloud & Infrastructure**
- Microsoft 365 subscriptions
- Azure cloud services
- Backup and storage solutions
- Virtualization technologies

🛡️ **Security Products**
- Firewalls and network security
- Endpoint protection
- Email security solutions
- VPN and remote access

🔧 **Managed Services**
- IT support packages
- Monitoring and maintenance
- Backup solutions
- Security management

Looking for something specific?"""
    
    # Contact information
    if any(phrase in user_message_lower for phrase in ["contact", "reach", "phone", "number", "email", "address", "location", "call", "get in touch"]):
        current_context["last_topic"] = "contact"
        
        return """**Contact Microserve:**

📞 **Phone**: 029 2 62992 or +263 77 349 0859
📧 **Email**: info@microserve.co.zw
🏢 **Address**: Bulawayo, Zimbabwe
🌐 **Website**: www.microserve.co.zw

**Office Hours**:
Monday - Friday: 8:00 AM - 5:00 PM
Saturday: 9:00 AM - 1:00 PM

**Support Available**:
Technical Support: support@microserve.co.zw
Sales Inquiries: sales@microserve.co.zw

Need to reach a specific department?"""
    
    # Pricing and costs
    if any(phrase in user_message_lower for phrase in ["price", "cost", "how much", "pricing", "quote", "rates", "pricelist", "price list"]):
        current_context["last_topic"] = "pricing"
        
        # First try to find pricing in documents
        doc_info = query_documents(user_message)
        if doc_info:
            return doc_info
        
        # Fallback response if no documents found
        return """**Pricing Information:**

Our pricing is customized based on your specific needs. I've checked our documentation but couldn't find specific price lists.

💼 **Service Models**:
- Project-based pricing (one-time implementations)
- Monthly retainer (ongoing support and services)
- Hourly rates (consulting and specific tasks)
- Managed service packages (comprehensive support)

📊 **Factors That Affect Pricing**:
- Scope of services required
- Business size and complexity
- Service level agreements
- Hardware/software requirements

💰 **Get a Custom Quote**:
For accurate pricing, contact our sales team who will:
1. Assess your specific requirements
2. Provide a detailed cost breakdown
3. Offer the most suitable pricing model

📞 **Contact Sales**: sales@microserve.co.zw or call 029 2 62992

Would you like me to help you with anything else while you wait for pricing details?"""
    
    # Support and help
    if any(phrase in user_message_lower for phrase in ["help", "support", "problem", "issue", "trouble", "not working"]):
        current_context["last_topic"] = "support"
        
        return """**Technical Support:**

We're here to help! Here's how to get support:

🔧 **Support Channels**:
- **Phone**: 029 2 62992 (Business Hours)
- **Email**: support@microserve.co.zw (24/7)
- **Emergency**: +263 77 349 0859 (Critical issues)

🕒 **Support Levels**:
- **Standard**: Response within 4 business hours
- **Priority**: Response within 2 hours
- **Emergency**: Immediate response for critical systems

📋 **When Contacting Support**:
Please provide:
- Your name and company
- Contact information
- Description of the issue
- Any error messages received

What seems to be the problem?"""
    
    # For specific technical questions
    technical_terms = ["server", "network", "cloud", "security", "software", "hardware", "implementation", "setup", "configure", "install"]
    if any(term in user_message_lower for term in technical_terms):
        return "I'd be happy to help with technical questions! Could you provide more specific details about what you need assistance with regarding " + user_message + "?"
    
    # Fallback to helpful guidance
    current_context["last_topic"] = "clarification"
    return "I'd love to help you! Could you tell me a bit more about what you're looking for? For example:\n\n• Information about Microserve and our services\n• Specific IT products or solutions\n• Contact details or support\n• Pricing and quotes\n\nOr just ask me anything about IT services! 💻"

# =========================
# STYLES WITH CENTERED INPUT BOX
# =========================
st.markdown("""
<style>
    /* Main app styling */
    .stApp {
        background: linear-gradient(135deg, #87CEEB 0%, #B3E0FF 50%, #87CEEB 100%) !important;
        min-height: 100vh;
        padding-bottom: 100px !important;
    }

    /* Header styling - restored to original position */
    .header-container {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 25px;
        margin-bottom: 20px !important;
        padding: 40px 0 10px 0 !important; /* INCREASED top padding to 40px */
    }
    
    .header-logo {
        height: 90px !important;
        width: auto;
        border-radius: 8px;
    }
    
    .header-title {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        font-size: 32px !important;
        font-weight: 800;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        line-height: 1.1;
    }
    
    .microserve-ai {
        color: #FF8C00;
    }
    
    .assistant {
        color: #FFFFFF;
        font-size: 28px !important;
    }

    /* Main content area - dynamic height */
    .main-content {
        min-height: 60vh !important;
        display: flex;
        flex-direction: column;
        margin-bottom: 0 !important;
    }

    /* When messages exist, expand content area */
    .main-content.has-messages {
        min-height: calc(100vh - 250px) !important;
    }

    /* Chat container */
    .chat-container {
        flex: 1;
        overflow-y: auto;
        padding: 5px 10px !important;
        margin-bottom: 10px !important;
    }

    /* User & bot bubbles */
    .user-bubble {
        text-align: right;
        margin-bottom: 8px !important;
    }
    .user-msg {
        display: inline-block;
        background-color: #FFFFFF;
        color: #000000;
        padding: 10px 14px !important;
        border-radius: 15px;
        max-width: 70%;
        border: 1px solid #000000;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .bot-bubble {
        text-align: left;
        margin-bottom: 8px !important;
    }
    .bot-msg {
        display: inline-block;
        background-color: #FFFFFF;
        color: #000000;
        padding: 10px 14px !important;
        border-radius: 15px;
        max-width: 70%;
        border: 1px solid #000000;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        white-space: pre-line;
    }
    .timestamp {
        font-size: 11px !important;
        color: #666666;
        margin-top: 2px !important;
    }


    
    /* Welcome message styling */
    .welcome-message {
        text-align: center;
        color: #666;
        font-style: italic;
        margin: 40px 0;
        font-size: 18px;
    }

    /* Input area styling */
    .stTextInput > div > div > input {
        border-radius: 25px !important;
        border: none !important;
        padding: 12px 20px !important;
        font-size: 16px !important;
        background-color: #FFFFFF !important;
        color: #000000 !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1) !important;
        transition: all 0.3s ease !important;
        caret-color: #FF8C00 !important;
    }
    
    .stTextInput > div > div > input::placeholder {
        color: #9E9E9E !important;
        font-weight: 400 !important;
    }
    
    .stTextInput > div > div > input:focus {
        background-color: #FFFFFF !important;
        border: none !important;
        color: #000000 !important;
        box-shadow: 0 4px 15px rgba(255, 140, 0, 0.3) !important;
        outline: none !important;
    }
    
    .stTextInput > div > div {
        border: none !important;
        background-color: transparent !important;
    }
    
    .stTextInput > div {
        border: none !important;
        background-color: transparent !important;
    }
    
    /* Send button */
    .stButton > button {
        background-color: #000000 !important;
        color: white !important;
        border: 2px solid #000000 !important;
        border-radius: 25px !important;
        padding: 12px 0 !important;
        font-size: 18px !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15) !important;
        transition: all 0.3s ease !important;
        height: 100% !important;
    }
    
    .stButton > button:hover {
        background-color: #333333 !important;
        border-color: #333333 !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25) !important;
        transform: translateY(-1px) !important;
    }
    
    /* Main container adjustments */
    .main .block-container {
        border: none !important;
        background-color: transparent !important;
        padding-bottom: 0 !important;
        padding-top: 0 !important;
    }
    
    .css-1d391kg {
        border: none !important;
    }
    
    /* Spinner styling */
    .stSpinner > div {
        background-color: transparent !important;
    }
    
    .stSpinner {
        background-color: transparent !important;
        border: none !important;
    }

    
    /* Remove extra padding from streamlit elements */
    .css-1v0mbdj {
        padding: 0 !important;
    }
    
    .css-1r6slb0 {
        padding: 0 !important;
    }
</style>
""", unsafe_allow_html=True)

# =========================
# HEADER (WITH PROPER SPACING)
# =========================
header_col1, header_col2, header_col3 = st.columns([1, 4, 1])

with header_col2:
    if logo:
        logo_html = f'<img src="data:image/png;base64,{logo_to_base64(logo)}" style="height: 120px; width: auto; border-radius: 8px;">'
    else:
        logo_html = f'<img src="{logo_url}" style="height: 120px; width: auto; border-radius: 8px;">'
    
    st.markdown(
        f"""
        <div style='display: flex; align-items: center; justify-content: center; gap: 25px; padding-top: 200px;'>
            {logo_html}
            <div style='display: flex; flex-direction: column; align-items: flex-start; justify-content: center;'>
                <span style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 32px; font-weight: 800; color: #FF8C00; white-space: nowrap;">Microserve AI</span>
                <span style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; font-size: 28px; font-weight: 800; color: #FFFFFF; white-space: nowrap;">Assistant</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
# =========================
# DISPLAY CHAT
# =========================
def display_chat():
    st.markdown("<div class='chat-container'>", unsafe_allow_html=True)
    for msg in st.session_state["messages"]:
        if msg["role"] == "user":
            st.markdown(f"""
            <div class='user-bubble'>
                <div class='user-msg'>{msg['content']}</div>
                <div class='timestamp'>{msg['time']}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class='bot-bubble'>
                <div class='bot-msg'>{msg['content']}</div>
                <div class='timestamp'>{msg['time']}</div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# =========================
# SEND MESSAGE
# =========================
def send_message():
    user_message = st.session_state.user_input.strip()
    if user_message:
        # Save user message
        st.session_state.messages.append({
            "role": "user",
            "content": user_message,
            "time": datetime.now().strftime("%H:%M")
        })

        # Generate enhanced response with document retrieval
        with st.spinner("Thinking..."):
            response = generate_enhanced_response(user_message)
            time.sleep(0.5)  # Reduced delay for better UX

        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "time": datetime.now().strftime("%H:%M")
        })

        st.session_state.user_input = ""

# =========================
# MAIN INTERFACE
# =========================
# Determine if we have messages for styling
has_messages = len(st.session_state["messages"]) > 0
content_class = "has-messages" if has_messages else ""

st.markdown(f'<div class="main-content {content_class}">', unsafe_allow_html=True)

# Show welcome message when no messages exist - MOVED HIGHER
if not has_messages:
    st.markdown(
        '''
        <div style="height: 100px;"></div>
        <div class="welcome-message">How can I help you today?</div>
        ''', 
        unsafe_allow_html=True
    )

display_chat()
st.markdown('</div>', unsafe_allow_html=True)

# =========================
# DYNAMIC INPUT (CENTERED INITIALLY, FIXED AFTER MESSAGES)
# =========================
# Determine if we have messages for styling
has_messages = len(st.session_state["messages"]) > 0

# Create custom container with manual positioning - NO BACKGROUND
st.markdown(f"""
<div style='
    position: fixed;
    bottom: {"20px" if has_messages else "200px"};
    left: {"0" if has_messages else "50%"};
    transform: {"none" if has_messages else "translateX(-50%)"};
    width: {"100%" if has_messages else "80%"};
    max-width: {"100%" if has_messages else "600px"};
    z-index: 1000;
    background: transparent;
    padding: {"15px 0" if has_messages else "0"};
    border: none;
'>
    <div style='max-width: 700px; margin: 0 auto;'>
""", unsafe_allow_html=True)

# Input area - dynamic positioning
col1, col2 = st.columns([5, 1])
with col1:
    st.text_input(
        "Type your message...", key="user_input", 
        placeholder="Type your message here...", label_visibility="collapsed"
    )
with col2:
    st.button(
        "➤", key="send_button", on_click=send_message,
        use_container_width=True, help="Send message"
    )

st.markdown('</div></div>', unsafe_allow_html=True)

# =========================
# AUTO-SCROLL SCRIPT
# =========================
st.markdown("""
<script>
    function scrollToBottom() {
        const chatContainer = document.querySelector('.chat-container');
        if (chatContainer) {
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }
    }
    
    // Scroll on load
    window.addEventListener('load', scrollToBottom);
    
    // Scroll when new messages are added
    const observer = new MutationObserver(scrollToBottom);
    observer.observe(document.querySelector('.chat-container'), { 
        childList: true, 
        subtree: true 
    });
    
    // Also scroll when the page changes
    window.addEventListener('resize', scrollToBottom);
</script>
""", unsafe_allow_html=True)