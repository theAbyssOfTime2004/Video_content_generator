"""
Streamlit Frontend - Brainrot Video Generator
Modern UI with progress tracking and customization options
"""
import streamlit as st
import requests
import time
from typing import Optional
from datetime import datetime

# Configure page
st.set_page_config(
    page_title="Brainrot Video Generator",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API configuration
API_URL = "http://localhost:8000"  # Will be overridden by env var in Docker

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
</style>
""", unsafe_allow_html=True)


def check_api_health() -> bool:
    """Check if API is healthy"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def create_video(pdf_file, user_id, video_duration, playback_speed, max_pages):
    """Submit video creation request to API"""
    try:
        files = {"pdf": pdf_file}
        data = {
            "user_id": user_id,
            "video_duration": video_duration,
            "playback_speed": playback_speed,
            "max_pdf_pages": max_pages
        }

        response = requests.post(
            f"{API_URL}/videos/",
            files=files,
            data=data,
            timeout=30
        )

        if response.status_code == 201:
            return response.json()
        else:
            st.error(f"Error: {response.text}")
            return None

    except Exception as e:
        st.error(f"Failed to create video: {str(e)}")
        return None


def get_task_status(task_id: str):
    """Get Celery task status"""
    try:
        response = requests.get(f"{API_URL}/tasks/{task_id}", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None


def get_video_details(video_id: str):
    """Get video details from database"""
    try:
        response = requests.get(f"{API_URL}/videos/{video_id}", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None


def main():
    # Header
    st.markdown('<h1 class="main-header">🎬 Brainrot Video Generator</h1>', unsafe_allow_html=True)

    # Check API health
    if not check_api_health():
        st.error("⚠️ API server is not responding. Please make sure the backend is running.")
        st.info("Run: `python api.py` or use Docker Compose")
        st.stop()

    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")

    # User ID (optional)
    user_id = st.sidebar.text_input(
        "User ID (optional)",
        placeholder="your-user-id",
        help="Optional identifier for tracking your videos"
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("Video Settings")

    # Video duration
    video_duration = st.sidebar.slider(
        "Video Duration (seconds)",
        min_value=10,
        max_value=120,
        value=50,
        step=5,
        help="Length of the background video"
    )

    # Audio playback speed
    playback_speed = st.sidebar.slider(
        "Audio Playback Speed",
        min_value=0.5,
        max_value=2.0,
        value=1.5,
        step=0.1,
        help="Speed multiplier for the audio (1.0 = normal, 1.5 = faster)"
    )

    # Max PDF pages
    max_pages = st.sidebar.slider(
        "Max PDF Pages to Process",
        min_value=1,
        max_value=50,
        value=10,
        step=1,
        help="Maximum number of pages to extract from PDF"
    )

    st.sidebar.markdown("---")

    # Show current settings
    with st.sidebar.expander("📋 Current Settings"):
        st.write(f"**Video Duration:** {video_duration}s")
        st.write(f"**Playback Speed:** {playback_speed}x")
        st.write(f"**Max Pages:** {max_pages}")

    # Main content
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📄 Upload PDF")
        st.info("Upload a PDF file to transform it into a brainrot-style video!")

        pdf_file = st.file_uploader(
            "Choose a PDF file",
            type=["pdf"],
            help="Maximum file size: 50MB"
        )

        if pdf_file:
            st.success(f"✅ File uploaded: {pdf_file.name} ({pdf_file.size / 1024 / 1024:.2f} MB)")

            if st.button("🚀 Generate Video", type="primary", use_container_width=True):
                with st.spinner("Submitting request..."):
                    video_data = create_video(
                        pdf_file,
                        user_id or None,
                        video_duration,
                        playback_speed,
                        max_pages
                    )

                if video_data:
                    st.session_state.video_id = video_data["id"]
                    st.session_state.task_id = video_data.get("celery_task_id")
                    st.session_state.video_created_at = datetime.now()
                    st.rerun()

    with col2:
        st.subheader("ℹ️ How It Works")
        st.markdown("""
        1. **Upload** your PDF file
        2. **Extract** text from PDF
        3. **Transform** to brainrot style
        4. **Generate** audio narration
        5. **Download** random video
        6. **Create** subtitles
        7. **Combine** everything!
        """)

    # Progress tracking
    if "video_id" in st.session_state and "task_id" in st.session_state:
        st.markdown("---")
        st.subheader("🔄 Processing Status")

        # Create placeholders
        progress_bar = st.progress(0)
        status_text = st.empty()
        metrics_cols = st.columns(4)

        # Poll for status
        max_polls = 600  # 10 minutes
        poll_count = 0

        while poll_count < max_polls:
            task_status = get_task_status(st.session_state.task_id)
            video_details = get_video_details(st.session_state.video_id)

            if task_status:
                status = task_status.get("status", "UNKNOWN")
                progress = task_status.get("progress", 0)
                current_step = task_status.get("current_step", "Processing...")

                # Update progress
                progress_bar.progress(progress / 100)
                status_text.info(f"**Status:** {status} | **Step:** {current_step}")

                # Update metrics
                if video_details:
                    with metrics_cols[0]:
                        st.metric("Status", video_details.get("status", "unknown"))

                    with metrics_cols[1]:
                        created = video_details.get("created_at", "")
                        if created:
                            created_time = datetime.fromisoformat(created.replace("Z", ""))
                            elapsed = (datetime.now() - created_time).total_seconds()
                            st.metric("Elapsed", f"{elapsed:.0f}s")

                    with metrics_cols[2]:
                        st.metric("Progress", f"{progress}%")

                    with metrics_cols[3]:
                        pages = video_details.get("max_pdf_pages", 0)
                        st.metric("PDF Pages", pages)

                # Check if completed
                if status == "SUCCESS":
                    progress_bar.progress(100)
                    st.balloons()

                    st.markdown('<div class="success-box">', unsafe_allow_html=True)
                    st.success("✅ Video generated successfully!")
                    st.markdown('</div>', unsafe_allow_html=True)

                    # Show video details
                    if video_details:
                        processing_time = video_details.get("processing_time_seconds")
                        if processing_time:
                            st.info(f"⏱️ Processing completed in {processing_time:.2f} seconds")

                        # Video URL
                        video_url = video_details.get("final_video_url")
                        if video_url:
                            st.subheader("🎥 Your Video")
                            st.video(video_url)

                            st.download_button(
                                label="⬇️ Download Video",
                                data=requests.get(video_url).content,
                                file_name=f"brainrot_{st.session_state.video_id}.mp4",
                                mime="video/mp4"
                            )

                            # Show brainrot text
                            brainrot_text = video_details.get("brainrot_text")
                            if brainrot_text:
                                with st.expander("📝 Generated Brainrot Text"):
                                    st.text_area("", brainrot_text, height=150, disabled=True)

                    # Clear session state
                    if st.button("✨ Generate Another Video"):
                        del st.session_state.video_id
                        del st.session_state.task_id
                        st.rerun()

                    break

                elif status == "FAILURE":
                    st.markdown('<div class="error-box">', unsafe_allow_html=True)
                    st.error(f"❌ Processing failed: {task_status.get('error', 'Unknown error')}")
                    st.markdown('</div>', unsafe_allow_html=True)

                    if st.button("🔄 Try Again"):
                        del st.session_state.video_id
                        del st.session_state.task_id
                        st.rerun()

                    break

            # Wait before next poll
            time.sleep(2)
            poll_count += 1

        if poll_count >= max_polls:
            st.warning("⏰ Processing timeout. Please check video status later.")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        <p>Made with ❤️ using Streamlit, FastAPI, and AI</p>
        <p>Powered by Groq LLM, Whisper AI, and Google TTS</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
