import cv2
import numpy as np
from scipy.spatial.distance import euclidean
from scipy.signal import savgol_filter
from scipy.fft import fft, fftfreq
import mediapipe as mp
import json
from typing import Dict, List, Tuple
import os
from datetime import datetime

class MovementCoherenceScorer:
    def __init__(self):
        """Initialize movement coherence analyzer."""
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
    def analyze_movement_coherence(self, video_path: str) -> Dict:
        """Analyze movement smoothness and coherence from video."""
        print("🔄 Analyzing movement coherence...")
        
        # Extract movement data
        movement_data = self._extract_movement_trajectories(video_path)
        
        if not movement_data:
            return self._get_default_results(video_path)
        
        # Calculate coherence metrics
        metrics = self._calculate_coherence_metrics(movement_data)
        scores = self._calculate_coherence_scores(metrics)
        
        return self._compile_results(metrics, scores, video_path)
    
    def _extract_movement_trajectories(self, video_path: str) -> Dict:
        """Extract smooth movement trajectories from video."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}
        
        trajectories = {
            'com': [],           # Center of mass
            'torso_angles': [],  # Torso orientation
            'limb_smoothness': [], # Limb movement smoothness
            'velocity_profiles': [], # Movement velocities
            'frame_times': []    # Timestamps
        }
        
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        
        prev_landmarks = None
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
                
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.pose.process(rgb_frame)
            
            if results.pose_landmarks:
                current_landmarks = self._extract_keypoints(results.pose_landmarks)
                
                if prev_landmarks is not None:
                    # Calculate movement metrics
                    com = self._calculate_center_of_mass(current_landmarks)
                    trajectories['com'].append(com)
                    
                    torso_angle = self._calculate_torso_angle(current_landmarks)
                    trajectories['torso_angles'].append(torso_angle)
                    
                    smoothness = self._calculate_limb_smoothness(prev_landmarks, current_landmarks)
                    trajectories['limb_smoothness'].append(smoothness)
                    
                    velocity = self._calculate_movement_velocity(prev_landmarks, current_landmarks, fps)
                    trajectories['velocity_profiles'].append(velocity)
                    
                    trajectories['frame_times'].append(frame_count / fps)
                
                prev_landmarks = current_landmarks
            
            frame_count += 1
            if frame_count > 300:  # Limit to 10 seconds
                break
                
        cap.release()
        return trajectories if trajectories['com'] else {}
    
    def _extract_keypoints(self, pose_landmarks) -> Dict:
        """Extract key joint positions."""
        keypoints = {}
        for idx, landmark in enumerate(pose_landmarks.landmark):
            if landmark.visibility > 0.5:
                keypoints[idx] = np.array([landmark.x, landmark.y, landmark.z])
        return keypoints
    
    def _calculate_center_of_mass(self, landmarks: Dict) -> np.ndarray:
        """Calculate approximate center of mass."""
        key_joints = [11, 12, 23, 24, 25, 26, 27, 28]  # Major body joints
        points = [landmarks[j] for j in key_joints if j in landmarks]
        return np.mean(points, axis=0) if points else np.array([0.5, 0.5, 0])
    
    def _calculate_torso_angle(self, landmarks: Dict) -> float:
        """Calculate torso orientation angle."""
        try:
            if 11 in landmarks and 12 in landmarks and 23 in landmarks and 24 in landmarks:
                shoulder_center = (landmarks[11] + landmarks[12]) / 2
                hip_center = (landmarks[23] + landmarks[24]) / 2
                torso_vector = hip_center - shoulder_center
                return float(np.arctan2(torso_vector[0], -torso_vector[1]))  # Angle from vertical
        except:
            pass
        return 0.0
    
    def _calculate_limb_smoothness(self, prev_landmarks: Dict, current_landmarks: Dict) -> float:
        """Calculate limb movement smoothness."""
        smoothness_scores = []
        limb_joints = [13, 14, 15, 16, 23, 24, 25, 26, 27, 28]  # Arms and legs
        
        for joint in limb_joints:
            if joint in prev_landmarks and joint in current_landmarks:
                movement = euclidean(current_landmarks[joint], prev_landmarks[joint])
                smoothness_scores.append(1.0 / (1.0 + movement * 10))  # Inverse of movement
        
        return np.mean(smoothness_scores) if smoothness_scores else 0.5
    
    def _calculate_movement_velocity(self, prev_landmarks: Dict, current_landmarks: Dict, fps: float) -> float:
        """Calculate overall movement velocity."""
        velocities = []
        for joint in prev_landmarks:
            if joint in current_landmarks:
                distance = euclidean(current_landmarks[joint][:2], prev_landmarks[joint][:2])
                velocity = distance * fps  # Normalized velocity
                velocities.append(velocity)
        
        return np.mean(velocities) if velocities else 0.0
    
    def _calculate_coherence_metrics(self, trajectories: Dict) -> Dict:
        """Calculate movement coherence metrics."""
        metrics = {}
        
        # Smoothness metrics
        metrics['velocity_consistency'] = self._calculate_velocity_consistency(trajectories['velocity_profiles'])
        metrics['trajectory_smoothness'] = self._calculate_trajectory_smoothness(trajectories['com'])
        metrics['torso_stability'] = self._calculate_torso_stability(trajectories['torso_angles'])
        metrics['limb_coordination'] = np.mean(trajectories['limb_smoothness'])
        
        # Rhythm and timing
        metrics['movement_rhythm'] = self._calculate_movement_rhythm(trajectories['velocity_profiles'])
        metrics['flow_continuity'] = self._calculate_flow_continuity(trajectories)
        
        return metrics
    
    def _calculate_velocity_consistency(self, velocities: List[float]) -> float:
        """Calculate consistency of movement velocities."""
        if len(velocities) < 5:
            return 0.7
            
        # Low variance = high consistency
        variance = np.var(velocities)
        consistency = 1.0 / (1.0 + variance * 10)
        return float(np.clip(consistency, 0.1, 0.95))
    
    def _calculate_trajectory_smoothness(self, com_trajectory: List[np.ndarray]) -> float:
        """Calculate smoothness of center of mass trajectory."""
        if len(com_trajectory) < 10:
            return 0.7
            
        try:
            # Convert to 2D array
            com_array = np.array([point[:2] for point in com_trajectory])
            
            # Calculate jerk (derivative of acceleration) - lower is smoother
            if len(com_array) > 5:
                # Smooth the trajectory first
                window_size = min(5, len(com_array) - 1)
                if window_size % 2 == 0:
                    window_size -= 1
                    
                smoothed_x = savgol_filter(com_array[:, 0], window_size, 2)
                smoothed_y = savgol_filter(com_array[:, 1], window_size, 2)
                
                # Calculate second derivative (acceleration)
                accel_x = np.diff(smoothed_x, 2)
                accel_y = np.diff(smoothed_y, 2)
                
                # Jerk is derivative of acceleration
                jerk_x = np.diff(accel_x)
                jerk_y = np.diff(accel_y)
                
                total_jerk = np.sqrt(np.mean(jerk_x**2) + np.mean(jerk_y**2))
                smoothness = 1.0 / (1.0 + total_jerk * 100)
                return float(np.clip(smoothness, 0.1, 0.95))
                
        except:
            pass
            
        return 0.7
    
    def _calculate_torso_stability(self, torso_angles: List[float]) -> float:
        """Calculate torso stability during movement."""
        if len(torso_angles) < 5:
            return 0.7
            
        # Low variation in torso angle = high stability
        angle_variance = np.var(torso_angles)
        stability = 1.0 / (1.0 + angle_variance * 50)
        return float(np.clip(stability, 0.1, 0.95))
    
    def _calculate_movement_rhythm(self, velocities: List[float]) -> float:
        """Calculate rhythmic consistency of movements."""
        if len(velocities) < 20:
            return 0.7
            
        try:
            # Use FFT to find dominant frequencies
            fft_values = np.abs(fft(velocities))
            freqs = fftfreq(len(velocities))
            
            # Find dominant frequency (ignore DC component)
            dominant_idx = np.argmax(fft_values[1:len(fft_values)//2]) + 1
            dominant_freq = freqs[dominant_idx]
            
            # Clear rhythm has strong dominant frequency
            rhythm_strength = fft_values[dominant_idx] / np.sum(fft_values)
            return float(np.clip(rhythm_strength * 2, 0.1, 0.95))
            
        except:
            pass
            
        return 0.7
    
    def _calculate_flow_continuity(self, trajectories: Dict) -> float:
        """Calculate overall movement flow and continuity."""
        scores = []
        
        # Check for consistent movement patterns
        if trajectories['velocity_profiles']:
            # Look for smooth velocity transitions
            velocity_changes = np.abs(np.diff(trajectories['velocity_profiles']))
            smooth_transitions = 1.0 - np.mean(velocity_changes) / np.max(velocity_changes) if np.max(velocity_changes) > 0 else 1.0
            scores.append(smooth_transitions)
        
        if trajectories['com']:
            # Check for continuous COM movement
            com_movements = [euclidean(trajectories['com'][i], trajectories['com'][i-1]) 
                           for i in range(1, len(trajectories['com']))]
            continuous_movement = 1.0 - np.var(com_movements) / np.mean(com_movements) if np.mean(com_movements) > 0 else 1.0
            scores.append(continuous_movement)
        
        return np.mean(scores) if scores else 0.7
    
    def _calculate_coherence_scores(self, metrics: Dict) -> Dict:
        """Calculate final coherence scores."""
        # Individual component scores (0-1, higher is better)
        component_scores = {
            'velocity_consistency': metrics['velocity_consistency'],
            'trajectory_smoothness': metrics['trajectory_smoothness'],
            'torso_stability': metrics['torso_stability'],
            'limb_coordination': metrics['limb_coordination'],
            'movement_rhythm': metrics['movement_rhythm'],
            'flow_continuity': metrics['flow_continuity']
        }
        
        # Overall coherence score (weighted average)
        weights = {
            'velocity_consistency': 0.20,
            'trajectory_smoothness': 0.25,
            'torso_stability': 0.15,
            'limb_coordination': 0.15,
            'movement_rhythm': 0.10,
            'flow_continuity': 0.15
        }
        
        overall_coherence = sum(weights[k] * component_scores[k] for k in weights)
        
        # Determine coherence level
        if overall_coherence >= 0.85:
            level = "🎯 EXPERT FLOW"
        elif overall_coherence >= 0.75:
            level = "🌟 ADVANCED RHYTHM"
        elif overall_coherence >= 0.65:
            level = "💫 GOOD COORDINATION"
        elif overall_coherence >= 0.55:
            level = "⚡ DEVELOPING FLOW"
        else:
            level = "🔄 NEEDS PRACTICE"
        
        return {
            'component_scores': {k: round(v, 3) for k, v in component_scores.items()},
            'overall_coherence': round(overall_coherence, 3),
            'coherence_level': level
        }
    
    def _get_default_results(self, video_path: str) -> Dict:
        """Return default results when no movement data is available."""
        video_name = os.path.basename(video_path)
        analysis_id = f"{video_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return {
            'analysis_id': analysis_id,
            'video_file': video_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'movement_coherence_analysis': {
                'overall_score': 0.7,
                'performance_level': "🔍 INSUFFICIENT DATA",
                'component_breakdown': {
                    'velocity_consistency': 0.7,
                    'trajectory_smoothness': 0.7,
                    'torso_stability': 0.7,
                    'limb_coordination': 0.7,
                    'movement_rhythm': 0.7,
                    'flow_continuity': 0.7
                },
                'technical_metrics': {
                    'velocity_consistency': 0.7,
                    'trajectory_smoothness': 0.7,
                    'torso_stability': 0.7,
                    'limb_coordination': 0.7,
                    'movement_rhythm': 0.7,
                    'flow_continuity': 0.7
                }
            },
            'interpretation_guide': {
                'velocity_consistency': 'How consistent movement speeds are throughout',
                'trajectory_smoothness': 'Smoothness of body center movement path',
                'torso_stability': 'How stable the core remains during movement',
                'limb_coordination': 'Synchronization between arms and legs',
                'movement_rhythm': 'Presence of consistent timing patterns',
                'flow_continuity': 'Seamless transitions between movements'
            },
            'analysis_metadata': {
                'data_quality': 'LOW',
                'frames_analyzed': 0,
                'version': '1.0'
            }
        }
    
    def _compile_results(self, metrics: Dict, scores: Dict, video_path: str) -> Dict:
        """Compile final results with tracking information."""
        video_name = os.path.basename(video_path)
        analysis_id = f"{video_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return {
            'analysis_id': analysis_id,
            'video_file': video_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'movement_coherence_analysis': {
                'overall_score': scores['overall_coherence'],
                'performance_level': scores['coherence_level'],
                'component_breakdown': scores['component_scores'],
                'technical_metrics': {k: round(v, 3) for k, v in metrics.items()}
            },
            'interpretation_guide': {
                'velocity_consistency': 'How consistent movement speeds are throughout',
                'trajectory_smoothness': 'Smoothness of body center movement path',
                'torso_stability': 'How stable the core remains during movement',
                'limb_coordination': 'Synchronization between arms and legs',
                'movement_rhythm': 'Presence of consistent timing patterns',
                'flow_continuity': 'Seamless transitions between movements'
            },
            'analysis_metadata': {
                'data_quality': 'HIGH',
                'frames_analyzed': len(metrics),
                'version': '1.0'
            }
        }

def append_to_json_file(new_result: Dict, filename: str = "movement_coherence_analysis.json"):
    """Append new analysis result to JSON file, creating array if needed."""
    try:
        # Try to load existing data
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                try:
                    existing_data = json.load(f)
                    # If it's a list, append to it
                    if isinstance(existing_data, list):
                        existing_data.append(new_result)
                        data_to_save = existing_data
                    else:
                        # If it's a single object, convert to list and append
                        data_to_save = [existing_data, new_result]
                except json.JSONDecodeError:
                    # File exists but is empty or invalid, start new list
                    data_to_save = [new_result]
        else:
            # File doesn't exist, start new list
            data_to_save = [new_result]
        
        # Save back to file
        with open(filename, 'w') as f:
            json.dump(data_to_save, f, indent=2)
        
        print(f"✅ Results appended to {filename}")
        return True
        
    except Exception as e:
        print(f"❌ Error appending to JSON file: {e}")
        return False

def main():
    """Main function to run movement coherence analysis."""
    scorer = MovementCoherenceScorer()
    
    try:
        video_path = "videos/gymNO.mp4"  # Same video structure as landing analysis
        
        print("\n" + "="*60)
        print("🔄 MOVEMENT COHERENCE ANALYZER")
        print("="*60)
        
        results = scorer.analyze_movement_coherence(video_path)
        
        coherence_data = results['movement_coherence_analysis']
        
        print(f"\n🎯 OVERALL MOVEMENT COHERENCE:")
        print(f"   Score: {coherence_data['overall_score']:.3f} / 1.000")
        print(f"   Level: {coherence_data['performance_level']}")
        
        print(f"\n📊 COMPONENT BREAKDOWN:")
        components = coherence_data['component_breakdown']
        for component, score in components.items():
            if score >= 0.8:
                status = "✅ EXCELLENT"
            elif score >= 0.7:
                status = "⚠️  GOOD"
            elif score >= 0.6:
                status = "🔶 DEVELOPING"
            else:
                status = "🚨 NEEDS WORK"
            print(f"   {component.replace('_', ' ').title():.<25} {score:.3f} {status}")
        
        print(f"\n💡 INTERPRETATION:")
        guide = results['interpretation_guide']
        for metric, description in guide.items():
            print(f"   • {metric.replace('_', ' ').title()}: {description}")
        
        print(f"\n🎯 KEY INSIGHTS:")
        overall = coherence_data['overall_score']
        if overall >= 0.85:
            print("   → Expert-level movement fluidity and control")
            print("   → Excellent body awareness and coordination")
            print("   → Smooth, efficient movement patterns")
        elif overall >= 0.75:
            print("   → Advanced movement coordination")
            print("   → Good rhythm and flow in movements")
            print("   → Consistent performance quality")
        elif overall >= 0.65:
            print("   → Developing movement coherence")
            print("   → Some fluidity with occasional breaks")
            print("   → Practice will improve consistency")
        else:
            print("   → Focus on fundamental movement patterns")
            print("   → Work on rhythm and timing")
            print("   → Develop body awareness and control")
        
        # Append results to JSON file instead of overwriting
        output_file = "movement_coherence_analysis.json"
        success = append_to_json_file(results, output_file)
        
        if success:
            print(f"\n💾 Results appended to: {output_file}")
            print(f"📈 Analysis ID: {results['analysis_id']}")
            print(f"🕒 Timestamp: {results['analysis_timestamp']}")
            print(f"🎬 Video: {results['video_file']}")
        else:
            print(f"\n❌ Failed to save results to {output_file}")
        
    except Exception as e:
        print(f"❌ Analysis error: {e}")
        print("💡 Please ensure the video file exists and contains clear movement sequences.")

if __name__ == "__main__":
    main()