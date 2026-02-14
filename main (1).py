from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import cv2
import numpy as np
import os

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def detect_ai_image(img):
    """Enhanced AI image detection with multiple metrics"""
    try:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # 1. Edge Analysis
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.count_nonzero(edges) / (h * w)
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        edge_strength = np.mean(np.sqrt(sobel_x**2 + sobel_y**2))
        
        # 2. Blur/Sharpness Analysis
        blur_variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # 3. Noise Analysis
        noise_std = np.std(gray)
        
        # 4. Color Distribution
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        color_variance = np.var(hsv[:, :, 1])
        
        # 5. Texture Pattern (simplified LBP)
        def calculate_texture_score(image):
            sampled = image[::20, ::20]  # Sample every 20 pixels
            if sampled.size == 0:
                return 0
            differences = []
            for i in range(sampled.shape[0] - 1):
                for j in range(sampled.shape[1] - 1):
                    diff = abs(int(sampled[i, j]) - int(sampled[i+1, j+1]))
                    differences.append(diff)
            return np.var(differences) if differences else 0
        
        texture_var = calculate_texture_score(gray)
        
        # Risk Scoring
        risk_score = 0
        indicators = []
        
        # Edge checks
        if edge_density < 0.05:
            risk_score += 20
            indicators.append("Unnaturally smooth edges")
        if edge_strength > 50:
            risk_score += 15
            indicators.append("Overly sharp edges")
        
        # Blur checks
        if blur_variance < 50:
            risk_score += 15
            indicators.append("Low detail variance")
        elif blur_variance > 800:
            risk_score += 10
            indicators.append("Excessive sharpness")
        
        # Noise checks
        if noise_std < 20:
            risk_score += 20
            indicators.append("Unnaturally low noise")
        
        # Color checks
        if color_variance < 200:
            risk_score += 15
            indicators.append("Flat color distribution")
        
        # Texture checks
        if texture_var < 50:
            risk_score += 15
            indicators.append("Uniform texture pattern")
        
        return {
            "risk_score": min(risk_score, 100),
            "edge_density": float(edge_density),
            "edge_strength": float(edge_strength),
            "blur_variance": float(blur_variance),
            "noise_std": float(noise_std),
            "color_variance": float(color_variance),
            "texture_variance": float(texture_var),
            "indicators": indicators
        }
    except Exception as e:
        print(f"Error in detect_ai_image: {str(e)}")
        return {
            "risk_score": 0,
            "error": str(e),
            "indicators": ["Analysis failed"]
        }


def detect_ai_video(cap):
    """Enhanced AI video detection"""
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if total_frames == 0:
            return {
                "risk_score": 0,
                "error": "Video has no frames",
                "indicators": ["Invalid video"]
            }
        
        # Sample frames
        frame_interval = max(10, total_frames // 30)
        frame_metrics = []
        temporal_diffs = []
        prev_gray = None
        
        frame_count = 0
        
        while frame_count < total_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % frame_interval == 0:
                metrics = detect_ai_image(frame)
                if "error" not in metrics:
                    frame_metrics.append(metrics)
                    
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    if prev_gray is not None:
                        diff = np.mean(np.abs(gray.astype(float) - prev_gray.astype(float)))
                        temporal_diffs.append(diff)
                    prev_gray = gray
            
            frame_count += 1
        
        cap.release()
        
        if not frame_metrics:
            return {
                "risk_score": 0,
                "error": "Could not analyze any frames",
                "indicators": ["Analysis failed"]
            }
        
        # Calculate average risk
        avg_risk = np.mean([m["risk_score"] for m in frame_metrics])
        
        # Temporal consistency check
        temporal_variance = np.var(temporal_diffs) if temporal_diffs else 0
        temporal_risk = 0
        
        if temporal_variance < 5:
            temporal_risk += 15
        elif temporal_variance > 100:
            temporal_risk += 10
        
        total_risk = min(avg_risk + temporal_risk, 100)
        
        # Collect indicators
        all_indicators = []
        for m in frame_metrics:
            all_indicators.extend(m.get("indicators", []))
        unique_indicators = list(set(all_indicators))
        
        return {
            "risk_score": float(total_risk),
            "frame_avg_risk": float(avg_risk),
            "temporal_variance": float(temporal_variance),
            "frames_analyzed": len(frame_metrics),
            "total_frames": total_frames,
            "fps": float(fps),
            "indicators": unique_indicators
        }
    except Exception as e:
        print(f"Error in detect_ai_video: {str(e)}")
        return {
            "risk_score": 0,
            "error": str(e),
            "indicators": ["Analysis failed"]
        }


@app.post("/analyze-video/")
async def analyze_video(file: UploadFile = File(...)):
    path = None
    try:
        print(f"Received file: {file.filename}")
        path = f"temp_{file.filename}"
        
        # Save uploaded file
        with open(path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        print(f"File saved: {path}")
        
        # Check if image or video
        if path.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp")):
            print("Processing as IMAGE...")
            img = cv2.imread(path)
            
            if img is None:
                return {
                    "error": "Failed to load image",
                    "type": "image",
                    "analysis": "❌ Error loading file"
                }
            
            detection_result = detect_ai_image(img)
            risk_score = detection_result.get("risk_score", 0)
            
            # Determine result
            if "error" in detection_result:
                result = f"❌ Error: {detection_result['error']}"
            elif risk_score >= 70:
                result = "🚨 Highly Likely AI Generated"
            elif risk_score >= 50:
                result = "⚠️ Possibly AI Generated"
            elif risk_score >= 30:
                result = "⚡ Uncertain - Some AI Indicators"
            else:
                result = "✅ Likely Real Image"
            
            return {
                "type": "image",
                "analysis": result,
                **detection_result
            }
        
        else:  # VIDEO
            print("Processing as VIDEO...")
            cap = cv2.VideoCapture(path)
            
            if not cap.isOpened():
                return {
                    "error": "Failed to load video",
                    "type": "video",
                    "analysis": "❌ Error loading file"
                }
            
            detection_result = detect_ai_video(cap)
            risk_score = detection_result.get("risk_score", 0)
            
            # Determine result
            if "error" in detection_result:
                result = f"❌ Error: {detection_result['error']}"
            elif risk_score >= 70:
                result = "🚨 Highly Likely AI Generated"
            elif risk_score >= 50:
                result = "⚠️ Possibly AI Generated"
            elif risk_score >= 30:
                result = "⚡ Uncertain - Some AI Indicators"
            else:
                result = "✅ Likely Real Video"
            
            return {
                "type": "video",
                "analysis": result,
                **detection_result
            }
    
    except Exception as e:
        print(f"ERROR in analyze_video: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "error": str(e),
            "analysis": "❌ Analysis failed"
        }
    
    finally:
        # Cleanup
        if path and os.path.exists(path):
            try:
                os.remove(path)
                print(f"Cleaned up: {path}")
            except:
                pass


@app.get("/")
async def root():
    return {"message": "AI Detection API is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)