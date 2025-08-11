// fetch_session_id.js
// Example: Fetch session ID from FastAPI /stream endpoint and log it

fetch('https://70fc65966e80.ngrok-free.app/stream?source_type=video&source_id=v1.mp4&model_names=head.pt')
  .then(response => {
    const sessionId = response.headers.get('X-Session-Id');
    console.log('Session ID:', sessionId);
    // You can now use sessionId for further API calls (like detection-events)
    // ... handle the video stream ...
  })
  .catch(error => {
    console.error('Error fetching stream:', error);
  });
