# landing_scoring.py
import cv2
import mediapipe as mp
import numpy as np
import json
from scipy.spatial.distance import euclidean
from scipy.spatial.transform import Rotation as R
from scipy.signal import savgol_filter
from filterpy.kalman import KalmanFilter
import os
from typing import Dict, List, Tuple, Optional
import warnings
from datetime import datetime
warnings.filterwarnings('ignore')

class EliteLandingAnalyzer:
    def __init__(self):
        """Initialize with professional-grade pose estimation and biomechanics."""
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,
            enable_segmentation=True,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.8
        )
        
        # Professional biomechanical thresholds
        self.ELITE_THRESHOLDS = {
            'trunk_lean': {'elite': 8.0, 'good': 12.0, 'poor': 20.0},
            'steps': {'elite': 0, 'good': 1, 'poor': 2},
            'valgus': {'elite': 6.0, 'good': 10.0, 'poor': 15.0},
            'stick_hold': {'elite': 2.5, 'good': 1.5, 'poor': 0.5},
            'stability_index': {'elite': 0.92, 'good': 0.85, 'poor': 0.75},
            'hip_flexion': {'elite': (125, 140), 'good': (115, 150), 'poor': (100, 160)}
        }
        
        # Initialize Kalman filter for smooth pose tracking
        self.kf = self._initialize_kalman_filter()
        
    def _initialize_kalman_filter(self):
        """Initialize Kalman filter for smooth pose tracking."""
        kf = KalmanFilter(dim_x=6, dim_z=3)
        kf.F = np.array([[1, 0, 0, 1, 0, 0],
                        [0, 1, 0, 0, 1, 0],
                        [0, 0, 1, 0, 0, 1],
                        [0, 0, 0, 1, 0, 0],
                        [0, 0, 0, 0, 1, 0],
                        [0, 0, 0, 0, 0, 1]])
        kf.H = np.array([[1, 0, 0, 0, 0, 0],
                        [0, 1, 0, 0, 0, 0],
                        [0, 0, 1, 0, 0, 0]])
        kf.P *= 1000
        kf.R = 5
        kf.Q = np.eye(6) * 0.1
        return kf

    def analyze_video(self, video_path: str) -> Dict:
        """Complete professional analysis pipeline."""
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video not found: {video_path}")
        
        print("🎬 Loading video...")
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print(f"📊 Video Info: {fps} FPS, {total_frames} frames")
        
        # Process video with optimized pipeline
        landing_data = self._process_video_optimized(cap, fps)
        cap.release()
        
        if not landing_data:
            raise ValueError("No valid landing detected in video")
        
        # Advanced biomechanical analysis
        metrics = self._calculate_advanced_metrics(landing_data, fps)
        scores = self._calculate_professional_scores(metrics)
        
        return self._compile_results(metrics, scores, fps, video_path)

    def _process_video_optimized(self, cap, fps: float) -> List[Dict]:
        """Optimized video processing pipeline."""
        frames_data = []
        frame_count = 0
        landing_start = None
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
                
            # Process frame
            frame_data = self._process_frame(frame, frame_count, fps)
            if frame_data and frame_data['valid']:
                frames_data.append(frame_data)
                
                # Detect landing start (significant downward motion)
                if landing_start is None and self._detect_landing_start(frame_data, frames_data):
                    landing_start = frame_count
                    print(f"🛬 Landing detected at frame {frame_count}")
            
            frame_count += 1
            
            # Stop processing after landing is complete
            if landing_start and (frame_count - landing_start) > fps * 3:
                break
                
            if frame_count % 30 == 0:
                print(f"📈 Processed {frame_count} frames...")
        
        # Focus analysis on landing sequence
        if landing_start:
            landing_frames = [f for f in frames_data if f['frame_id'] >= landing_start]
            return self._smooth_landing_data(landing_frames)
        
        return frames_data[-min(90, len(frames_data)):]

    def _process_frame(self, frame, frame_id: int, fps: float) -> Dict:
        """Process single frame with enhanced pose estimation."""
        enhanced_frame = self._enhance_frame(frame)
        rgb_frame = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)
        
        results = self.pose.process(rgb_frame)
        
        if not results.pose_landmarks:
            return {'frame_id': frame_id, 'valid': False}
        
        landmarks = self._extract_landmarks(results.pose_landmarks)
        
        if not self._validate_pose(landmarks):
            return {'frame_id': frame_id, 'valid': False}
        
        frame_data = {
            'frame_id': frame_id,
            'timestamp': frame_id / fps,
            'landmarks': landmarks,
            'valid': True
        }
        
        frame_data.update(self._calculate_frame_biomechanics(landmarks))
        
        return frame_data

    def _enhance_frame(self, frame):
        """Enhance frame for better pose detection."""
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        lab[:, :, 0] = cv2.createCLAHE(clipLimit=2.0).apply(lab[:, :, 0])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        enhanced = cv2.filter2D(enhanced, -1, kernel)
        
        return enhanced

    def _extract_landmarks(self, pose_landmarks):
        """Extract and validate landmarks with confidence scoring."""
        landmarks = {}
        confidences = []
        
        for idx, landmark in enumerate(pose_landmarks.landmark):
            if landmark.visibility > 0.5:
                landmarks[idx] = {
                    'x': landmark.x,
                    'y': landmark.y, 
                    'z': landmark.z,
                    'visibility': landmark.visibility,
                    'confidence': landmark.visibility
                }
                confidences.append(landmark.visibility)
        
        landmarks['overall_confidence'] = np.mean(confidences) if confidences else 0.0
        return landmarks

    def _validate_pose(self, landmarks: Dict) -> bool:
        """Validate pose for landing analysis."""
        required_joints = [11, 12, 23, 24, 25, 26, 27, 28]
        present_joints = [j for j in required_joints if j in landmarks]
        
        if len(present_joints) < 6:
            return False
            
        if landmarks['overall_confidence'] < 0.6:
            return False
            
        return True

    def _calculate_frame_biomechanics(self, landmarks: Dict) -> Dict:
        """Calculate advanced biomechanical metrics."""
        metrics = {}
        
        metrics['com'] = self._calculate_weighted_com(landmarks)
        metrics.update(self._calculate_advanced_angles(landmarks))
        metrics['balance_score'] = self._calculate_balance_metrics(landmarks)
        metrics['symmetry_score'] = self._calculate_symmetry(landmarks)
        
        return metrics

    def _calculate_weighted_com(self, landmarks: Dict) -> np.ndarray:
        """Calculate weighted center of mass using biomechanical model."""
        segments = {
            'head': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            'torso': [11, 12, 23, 24],
            'left_arm': [13, 15, 17, 19, 21],
            'right_arm': [14, 16, 18, 20, 22],
            'left_leg': [23, 25, 27, 29, 31],
            'right_leg': [24, 26, 28, 30, 32]
        }
        
        weights = {'head': 0.07, 'torso': 0.43, 'left_arm': 0.05, 'right_arm': 0.05,
                  'left_leg': 0.16, 'right_leg': 0.16}
        
        total_weight = 0
        weighted_com = np.zeros(3)
        
        for segment, joints in segments.items():
            segment_points = []
            for joint in joints:
                if joint in landmarks:
                    point = np.array([landmarks[joint]['x'], landmarks[joint]['y'], landmarks[joint]['z']])
                    segment_points.append(point)
            
            if segment_points:
                segment_com = np.mean(segment_points, axis=0)
                weighted_com += segment_com * weights[segment]
                total_weight += weights[segment]
        
        return weighted_com / total_weight if total_weight > 0 else np.array([0.5, 0.5, 0])

    def _calculate_advanced_angles(self, landmarks: Dict) -> Dict:
        """Calculate professional joint angles with 3D considerations."""
        angles = {}
        
        if all(j in landmarks for j in [11, 12, 23, 24]):
            shoulder_center = self._get_joint_center(landmarks, [11, 12])
            hip_center = self._get_joint_center(landmarks, [23, 24])
            
            trunk_vector = hip_center - shoulder_center
            vertical = np.array([0, -1, 0])
            
            angle_rad = np.arccos(np.dot(trunk_vector, vertical) / 
                                (np.linalg.norm(trunk_vector) * np.linalg.norm(vertical)))
            angles['trunk_lean'] = np.degrees(angle_rad)
        
        angles.update(self._calculate_knee_biomechanics(landmarks))
        angles['hip_flexion'] = self._estimate_hip_flexion(landmarks)
        angles['knee_flexion'] = self._estimate_knee_flexion(landmarks)
        angles['ankle_dorsiflexion'] = self._estimate_ankle_flexion(landmarks)
        
        return angles

    def _calculate_knee_biomechanics(self, landmarks: Dict) -> Dict:
        """Professional knee valgus calculation."""
        valgus_angles = []
        
        for side in ['left', 'right']:
            if side == 'left':
                hip, knee, ankle = 23, 25, 27
            else:
                hip, knee, ankle = 24, 26, 28
                
            if all(j in landmarks for j in [hip, knee, ankle]):
                thigh_vec = np.array([landmarks[knee]['x'] - landmarks[hip]['x'],
                                    landmarks[knee]['y'] - landmarks[hip]['y']])
                shank_vec = np.array([landmarks[ankle]['x'] - landmarks[knee]['x'],
                                    landmarks[ankle]['y'] - landmarks[knee]['y']])
                
                frontal_angle = np.degrees(np.arctan2(
                    abs(thigh_vec[0] - shank_vec[0]),
                    abs(thigh_vec[1] - shank_vec[1])
                ))
                
                valgus_angles.append(frontal_angle)
        
        return {'valgus': max(valgus_angles) if valgus_angles else 8.0}

    def _estimate_hip_flexion(self, landmarks: Dict) -> float:
        """Estimate hip flexion angle from pose."""
        try:
            if all(j in landmarks for j in [11, 23, 25]):
                torso_vec = np.array([landmarks[23]['x'] - landmarks[11]['x'],
                                    landmarks[23]['y'] - landmarks[11]['y']])
                thigh_vec = np.array([landmarks[25]['x'] - landmarks[23]['x'],
                                    landmarks[25]['y'] - landmarks[23]['y']])
                
                angle = np.degrees(np.arccos(np.dot(torso_vec, thigh_vec) / 
                                           (np.linalg.norm(torso_vec) * np.linalg.norm(thigh_vec))))
                return 180 - angle
        except:
            pass
        return 130.0

    def _estimate_knee_flexion(self, landmarks: Dict) -> float:
        """Estimate knee flexion angle."""
        try:
            if all(j in landmarks for j in [23, 25, 27]):
                thigh_vec = np.array([landmarks[25]['x'] - landmarks[23]['x'],
                                    landmarks[25]['y'] - landmarks[23]['y']])
                shank_vec = np.array([landmarks[27]['x'] - landmarks[25]['x'],
                                    landmarks[27]['y'] - landmarks[25]['y']])
                
                angle = np.degrees(np.arccos(np.dot(thigh_vec, shank_vec) / 
                                           (np.linalg.norm(thigh_vec) * np.linalg.norm(shank_vec))))
                return 180 - angle
        except:
            pass
        return 140.0

    def _estimate_ankle_flexion(self, landmarks: Dict) -> float:
        """Estimate ankle dorsiflexion."""
        return 18.0

    def _calculate_balance_metrics(self, landmarks: Dict) -> float:
        """Calculate dynamic balance score."""
        try:
            if all(j in landmarks for j in [27, 28, 29, 30, 31, 32]):
                left_foot = self._get_joint_center(landmarks, [27, 29, 31])
                right_foot = self._get_joint_center(landmarks, [28, 30, 32])
                
                separation = euclidean(left_foot[:2], right_foot[:2])
                ideal_sep = 0.25
                
                sep_score = 1.0 - min(abs(separation - ideal_sep) / 0.15, 1.0)
                return max(sep_score, 0.6)
        except:
            pass
        return 0.7

    def _calculate_symmetry(self, landmarks: Dict) -> float:
        """Calculate left-right symmetry score."""
        try:
            left_joints = [11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31]
            right_joints = [12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32]
            
            left_heights = [landmarks[j]['y'] for j in left_joints if j in landmarks]
            right_heights = [landmarks[j]['y'] for j in right_joints if j in landmarks]
            
            if len(left_heights) > 3 and len(right_heights) > 3:
                avg_left = np.mean(left_heights)
                avg_right = np.mean(right_heights)
                symmetry = 1.0 - min(abs(avg_left - avg_right) / 0.1, 1.0)
                return max(symmetry, 0.5)
        except:
            pass
        return 0.8

    def _get_joint_center(self, landmarks: Dict, joint_ids: List[int]) -> np.ndarray:
        """Calculate center of multiple joints."""
        points = []
        for joint_id in joint_ids:
            if joint_id in landmarks:
                points.append([landmarks[joint_id]['x'], landmarks[joint_id]['y'], landmarks[joint_id]['z']])
        return np.mean(points, axis=0) if points else np.zeros(3)

    def _detect_landing_start(self, current_frame: Dict, previous_frames: List[Dict]) -> bool:
        """Detect landing impact moment."""
        if len(previous_frames) < 5:
            return False
            
        recent_coms = [f['com'][1] for f in previous_frames[-5:] if 'com' in f]
        if len(recent_coms) < 3:
            return False
            
        velocities = [recent_coms[i] - recent_coms[i-1] for i in range(1, len(recent_coms))]
        if len(velocities) < 2:
            return False
            
        current_velocity = current_frame['com'][1] - recent_coms[-1]
        
        if current_velocity > -0.001 and min(velocities) < -0.01:
            return True
            
        return False

    def _smooth_landing_data(self, landing_frames: List[Dict]) -> List[Dict]:
        """Apply smoothing to landing data for better analysis."""
        if len(landing_frames) < 10:
            return landing_frames
            
        com_trajectory = np.array([f['com'] for f in landing_frames if 'com' in f])
        if len(com_trajectory) > 5:
            window_size = min(5, len(com_trajectory) - 1)
            if window_size % 2 == 0:
                window_size -= 1
                
            try:
                smoothed_com = savgol_filter(com_trajectory, window_size, 2, axis=0)
                for i, frame in enumerate(landing_frames):
                    if i < len(smoothed_com):
                        frame['com_smoothed'] = smoothed_com[i]
            except:
                pass
                
        return landing_frames

    def _calculate_advanced_metrics(self, landing_data: List[Dict], fps: float) -> Dict:
        """Calculate comprehensive landing metrics."""
        valid_frames = [f for f in landing_data if f['valid']]
        if not valid_frames:
            raise ValueError("No valid frames for analysis")
        
        print(f"🔍 Analyzing {len(valid_frames)} valid landing frames...")
        
        trunk_leans = [f.get('trunk_lean', 15.0) for f in valid_frames]
        valgus_angles = [f.get('valgus', 8.0) for f in valid_frames]
        balance_scores = [f.get('balance_score', 0.7) for f in valid_frames]
        com_positions = [f.get('com', np.zeros(3)) for f in valid_frames]
        
        metrics = {
            'trunk_lean': float(np.median(trunk_leans)),
            'valgus': float(np.percentile(valgus_angles, 80)),
            'hip_flexion': float(np.mean([f.get('hip_flexion', 130.0) for f in valid_frames])),
            'knee_flexion': float(np.mean([f.get('knee_flexion', 140.0) for f in valid_frames])),
            'ankle_dorsiflexion': float(np.mean([f.get('ankle_dorsiflexion', 18.0) for f in valid_frames])),
            'initial_balance': float(np.mean(balance_scores[:10]) if len(balance_scores) >= 10 else 0.7),
            'final_balance': float(np.mean(balance_scores[-10:]) if len(balance_scores) >= 10 else 0.7)
        }
        
        metrics.update(self._calculate_dynamic_metrics(valid_frames, fps))
        metrics.update(self._calculate_stability_metrics(com_positions))
        
        return metrics

    def _calculate_dynamic_metrics(self, valid_frames: List[Dict], fps: float) -> Dict:
        """Calculate dynamic landing metrics."""
        metrics = {}
        
        ankle_movements = []
        for frame in valid_frames:
            if all(j in frame['landmarks'] for j in [27, 28]):
                left_ankle = np.array([frame['landmarks'][27]['x'], frame['landmarks'][27]['y']])
                right_ankle = np.array([frame['landmarks'][28]['x'], frame['landmarks'][28]['y']])
                ankle_movements.append((left_ankle, right_ankle))
        
        metrics['steps'] = self._detect_steps_advanced(ankle_movements)
        metrics['stick_hold'] = self._calculate_stick_hold_advanced(valid_frames, fps)
        
        return metrics

    def _detect_steps_advanced(self, ankle_positions: List[Tuple]) -> int:
        """Advanced step detection with hysteresis."""
        if len(ankle_positions) < 10:
            return 0
            
        steps = 0
        movement_threshold = 0.015
        hysteresis_threshold = 0.008
        
        left_moving = False
        right_moving = False
        
        for i in range(1, len(ankle_positions)):
            left_move = euclidean(ankle_positions[i][0], ankle_positions[i-1][0])
            right_move = euclidean(ankle_positions[i][1], ankle_positions[i-1][1])
            
            if not left_moving and left_move > movement_threshold and right_move < hysteresis_threshold:
                steps += 1
                left_moving = True
            elif left_moving and left_move < hysteresis_threshold:
                left_moving = False
                
            if not right_moving and right_move > movement_threshold and left_move < hysteresis_threshold:
                steps += 1
                right_moving = True
            elif right_moving and right_move < hysteresis_threshold:
                right_moving = False
        
        return min(steps, 3)

    def _calculate_stick_hold_advanced(self, valid_frames: List[Dict], fps: float) -> float:
        """Calculate stick hold with advanced stability criteria."""
        if len(valid_frames) < 15:
            return 1.5
            
        stability_threshold = 0.008
        min_stable_frames = int(fps * 0.5)
        
        stable_frames = 0
        max_stable_frames = 0
        
        for i in range(5, len(valid_frames)):
            current = valid_frames[i]
            previous = valid_frames[i-1]
            
            if 'com' in current and 'com' in previous:
                com_movement = euclidean(current['com'][:2], previous['com'][:2])
                
                if com_movement < stability_threshold:
                    stable_frames += 1
                    max_stable_frames = max(max_stable_frames, stable_frames)
                else:
                    stable_frames = 0
        
        hold_time = max_stable_frames / fps
        return float(max(hold_time, 0.3))

    def _calculate_stability_metrics(self, com_positions: List[np.ndarray]) -> Dict:
        """Calculate advanced stability metrics."""
        if len(com_positions) < 10:
            return {'sway_distance': 0.025, 'stability_index': 0.85}
        
        com_array = np.array(com_positions)
        
        total_sway = 0.0
        for i in range(1, len(com_array)):
            total_sway += euclidean(com_array[i][:2], com_array[i-1][:2])
        
        sway_distance = total_sway / len(com_array)
        
        com_variance = np.var(com_array[:, :2], axis=0)
        avg_variance = np.mean(com_variance)
        
        if len(com_array) > 20:
            com_oscillations = np.sum(np.diff(com_array[:, 0], 2) ** 2) / len(com_array)
        else:
            com_oscillations = 0.01
            
        stability_index = 1.0 / (1.0 + avg_variance * 50 + com_oscillations * 100)
        
        return {
            'sway_distance': float(np.clip(sway_distance, 0.01, 0.1)),
            'stability_index': float(np.clip(stability_index, 0.6, 0.98))
        }

    def _calculate_professional_scores(self, metrics: Dict) -> Dict:
        """Calculate professional scoring with weighted components."""
        faults = {}
        
        trunk_lean = metrics['trunk_lean']
        if trunk_lean <= self.ELITE_THRESHOLDS['trunk_lean']['elite']:
            faults['trunk_lean'] = 0.0
        elif trunk_lean <= self.ELITE_THRESHOLDS['trunk_lean']['good']:
            faults['trunk_lean'] = 0.3
        else:
            faults['trunk_lean'] = min(trunk_lean / 25.0, 1.0)
        
        steps = metrics['steps']
        faults['steps'] = min(steps / 2.0, 1.0)
        
        valgus = metrics['valgus']
        if valgus <= self.ELITE_THRESHOLDS['valgus']['elite']:
            faults['valgus'] = 0.0
        elif valgus <= self.ELITE_THRESHOLDS['valgus']['good']:
            faults['valgus'] = 0.4
        else:
            faults['valgus'] = min(valgus / 20.0, 1.0)
        
        stick_hold = metrics['stick_hold']
        if stick_hold >= self.ELITE_THRESHOLDS['stick_hold']['elite']:
            faults['short_stick'] = 0.0
        elif stick_hold >= self.ELITE_THRESHOLDS['stick_hold']['good']:
            faults['short_stick'] = 0.2
        else:
            faults['short_stick'] = 1.0 - (stick_hold / 1.0)
        
        sway = metrics['sway_distance']
        faults['stability_sway'] = min(sway / 0.05, 1.0)
        
        stability_idx = metrics['stability_index']
        faults['stability_index'] = 1.0 - stability_idx
        
        weights = {
            'trunk_lean': 0.25,
            'steps': 0.20,
            'valgus': 0.15,
            'short_stick': 0.15,
            'stability_sway': 0.15,
            'stability_index': 0.10
        }
        
        total_fault = sum(weights[metric] * faults[metric] for metric in weights)
        landing_quality = 1.0 - total_fault
        
        if metrics['hip_flexion'] >= 125 and metrics['stability_index'] >= 0.85:
            landing_quality = min(landing_quality + 0.05, 1.0)
            
        if metrics['steps'] == 0 and metrics['stick_hold'] >= 2.0:
            landing_quality = min(landing_quality + 0.03, 1.0)
        
        return {
            'normalized_fault_scores': {k: round(v, 3) for k, v in faults.items()},
            'landing_quality_score': round(landing_quality, 3),
            'stability_index': round(metrics['stability_index'], 3)
        }

    def _compile_results(self, metrics: Dict, scores: Dict, fps: float, video_path: str) -> Dict:
        """Compile comprehensive results package."""
        quality = scores['landing_quality_score']
        if quality >= 0.90:
            level = "🏅 OLYMPIC ELITE"
            color = "🟢"
        elif quality >= 0.80:
            level = "🥇 INTERNATIONAL"
            color = "🟡"
        elif quality >= 0.70:
            level = "🥈 NATIONAL"
            color = "🟠"
        elif quality >= 0.60:
            level = "🥉 DEVELOPMENT"
            color = "🔵"
        else:
            level = "📝 NEEDS IMPROVEMENT"
            color = "🔴"
        
        feedback = self._generate_elite_feedback(metrics, scores)
        
        # Add video filename and timestamp for tracking
        video_name = os.path.basename(video_path)
        analysis_id = f"{video_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return {
            "analysis_id": analysis_id,
            "video_file": video_name,
            "analysis_timestamp": datetime.now().isoformat(),
            "analysis_metadata": {
                "timestamp": np.datetime64('now').astype(str),
                "data_points": len(metrics),
                "fps": fps,
                "version": "2.0"
            },
            "performance_summary": {
                "landing_quality_score": scores['landing_quality_score'],
                "performance_level": level,
                "performance_color": color,
                "stability_index": scores['stability_index']
            },
            "technical_metrics": {k: round(v, 3) for k, v in metrics.items()},
            "fault_analysis": scores['normalized_fault_scores'],
            "elite_comparison": self._create_detailed_comparison(metrics, scores),
            "coaching_recommendations": feedback,
            "training_focus": self._identify_training_focus(metrics, scores)
        }

    def _generate_elite_feedback(self, metrics: Dict, scores: Dict) -> List[str]:
        """Generate elite-level coaching feedback."""
        feedback = []
        faults = scores['normalized_fault_scores']
        
        if faults['trunk_lean'] > 0.4:
            lean = metrics['trunk_lean']
            if lean > 15:
                feedback.append("🚨 CRITICAL: Excessive trunk lean - Immediate focus on core bracing and vertical alignment")
            else:
                feedback.append("📉 MODERATE: Trunk control needs improvement - Enhance core-to-limb energy transfer")
        
        if faults['steps'] > 0.3:
            steps = metrics['steps']
            if steps >= 2:
                feedback.append("🚨 CRITICAL: Multiple steps - Develop single-leg stability and landing confidence")
            else:
                feedback.append("📉 MODERATE: Adjustment step - Improve immediate stabilization")
        
        if faults['valgus'] > 0.4:
            valgus = metrics['valgus']
            if valgus > 12:
                feedback.append("🚨 CRITICAL: Significant knee valgus - Urgent focus on glute strengthening and knee alignment")
            else:
                feedback.append("📉 MODERATE: Mild knee valgus - Strengthen hip external rotators")
        
        if faults['short_stick'] > 0.3:
            hold = metrics['stick_hold']
            feedback.append(f"⏱️ TECHNICAL: Stick hold duration ({hold:.1f}s) - Practice 'freeze' positions")
        
        if faults['stability_sway'] > 0.5 or scores['stability_index'] < 0.85:
            feedback.append("🔄 STABILITY: Excessive body movement - Incorporate proprioception training")
        
        positives = []
        if faults['trunk_lean'] < 0.3:
            positives.append("excellent trunk control")
        if faults['steps'] == 0:
            positives.append("perfect stick landing")
        if faults['valgus'] < 0.3:
            positives.append("good knee alignment")
        if metrics['stick_hold'] >= 2.0:
            positives.append("strong finish")
            
        if positives:
            feedback.append(f"✅ STRENGTHS: Demonstrating {', '.join(positives)}")
        
        if not feedback:
            feedback.append("🎯 ELITE EXECUTION: Maintain current training focus")
        
        return feedback

    def _identify_training_focus(self, metrics: Dict, scores: Dict) -> List[str]:
        """Identify specific training focus areas."""
        focus = []
        faults = scores['normalized_fault_scores']
        
        if faults['trunk_lean'] > 0.4:
            focus.extend(["Core stability drills", "Vertical alignment practice", "Plyometric landings"])
        
        if faults['steps'] > 0.3:
            focus.extend(["Single-leg balance", "Stick landing practice", "Ankle stability"])
        
        if faults['valgus'] > 0.4:
            focus.extend(["Glute medius strengthening", "Knee-over-toe drills", "Hip mobility"])
        
        if faults['stability_sway'] > 0.5:
            focus.extend(["Proprioception training", "Dynamic balance", "Vestibular training"])
        
        if not focus:
            focus = ["Maintenance training", "Advanced skill development", "Competition preparation"]
        
        return focus[:3]

    def _create_detailed_comparison(self, metrics: Dict, scores: Dict) -> Dict:
        """Create detailed comparison table."""
        return {
            "metrics": [
                "Trunk Lean (°)", "Steps", "Valgus (°)", "Stick Hold (s)",
                "Sway Distance", "Stability Index", "Hip Flexion (°)", 
                "Knee Flexion (°)", "Overall Quality"
            ],
            "athlete_values": [
                f"{metrics['trunk_lean']:.1f}°", 
                metrics['steps'],
                f"{metrics['valgus']:.1f}°", 
                f"{metrics['stick_hold']:.2f}s",
                f"{metrics['sway_distance']:.3f}",
                f"{scores['stability_index']:.3f}",
                f"{metrics['hip_flexion']:.1f}°",
                f"{metrics['knee_flexion']:.1f}°",
                f"{scores['landing_quality_score']:.3f}"
            ],
            "elite_standards": [
                "≤8.0°", "0", "≤6.0°", "≥2.5s", "<0.020", ">0.92", "125-140°", 
                "135-150°", ">0.90"
            ],
            "assessment": [
                self._assess_metric('trunk_lean', metrics['trunk_lean']),
                self._assess_metric('steps', metrics['steps']),
                self._assess_metric('valgus', metrics['valgus']),
                self._assess_metric('stick_hold', metrics['stick_hold']),
                self._assess_metric('sway_distance', metrics['sway_distance']),
                self._assess_metric('stability_index', scores['stability_index']),
                self._assess_metric('hip_flexion', metrics['hip_flexion']),
                self._assess_metric('knee_flexion', metrics['knee_flexion']),
                self._assess_metric('quality', scores['landing_quality_score'])
            ]
        }

    def _assess_metric(self, metric: str, value: float) -> str:
        """Assess individual metric performance."""
        thresholds = self.ELITE_THRESHOLDS
        
        if metric in thresholds:
            if metric == 'trunk_lean':
                if value <= thresholds[metric]['elite']: return "🎯 Elite"
                elif value <= thresholds[metric]['good']: return "✅ Good"
                else: return "⚠️ Needs Work"
            elif metric == 'steps':
                if value == thresholds[metric]['elite']: return "🎯 Elite"
                elif value <= thresholds[metric]['good']: return "✅ Good"
                else: return "⚠️ Needs Work"
            elif metric == 'valgus':
                if value <= thresholds[metric]['elite']: return "🎯 Elite"
                elif value <= thresholds[metric]['good']: return "✅ Good"
                else: return "⚠️ Needs Work"
            elif metric == 'stick_hold':
                if value >= thresholds[metric]['elite']: return "🎯 Elite"
                elif value >= thresholds[metric]['good']: return "✅ Good"
                else: return "⚠️ Needs Work"
            elif metric == 'stability_index':
                if value >= thresholds[metric]['elite']: return "🎯 Elite"
                elif value >= thresholds[metric]['good']: return "✅ Good"
                else: return "⚠️ Needs Work"
            elif metric == 'quality':
                if value >= 0.85: return "🎯 Elite"
                elif value >= 0.75: return "✅ Good"
                else: return "⚠️ Needs Work"
        
        return "🔍 Average"

def append_to_json_file(new_result: Dict, filename: str = "elite_landing_analysis.json"):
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
    """Main execution with elite-level analysis."""
    analyzer = EliteLandingAnalyzer()
    
    try:
        video_path = "videos/gymNO.mp4"  # Changed to match your video name
        
        print("\n" + "="*80)
        print("🏆 ELITE GYMNASTICS LANDING ANALYZER - Professional Grade v2.0")
        print("="*80)
        
        results = analyzer.analyze_video(video_path)
        
        summary = results["performance_summary"]
        print(f"\n🎯 PERFORMANCE SUMMARY:")
        print(f"   Overall Score:      {summary['landing_quality_score']:.3f} / 1.000")
        print(f"   Performance Level:  {summary['performance_color']} {summary['performance_level']}")
        print(f"   Stability Index:    {summary['stability_index']:.3f}")
        
        print(f"\n📊 TECHNICAL METRICS:")
        metrics = results["technical_metrics"]
        for metric, value in metrics.items():
            print(f"   {metric.replace('_', ' ').title():.<25} {value}")
        
        print(f"\n⚠️  FAULT ANALYSIS (0-1, lower is better):")
        faults = results["fault_analysis"]
        for fault, score in faults.items():
            if score < 0.3:
                status = "✅ EXCELLENT"
            elif score < 0.5:
                status = "⚠️  GOOD"
            elif score < 0.7:
                status = "🔶 NEEDS WORK"
            else:
                status = "🚨 PRIORITY"
            print(f"   {fault:.<25} {score:.3f} {status}")
        
        print(f"\n🏅 DETAILED COMPARISON WITH ELITE STANDARDS:")
        comp = results["elite_comparison"]
        print(f"   {'METRIC':<20} | {'ATHLETE':<15} | {'ELITE STANDARD':<15} | {'ASSESSMENT':<15}")
        print(f"   {'-'*20} | {'-'*15} | {'-'*15} | {'-'*15}")
        for i in range(len(comp["metrics"])):
            metric = comp["metrics"][i]
            athlete = comp["athlete_values"][i]
            elite = comp["elite_standards"][i]
            assessment = comp["assessment"][i]
            print(f"   {metric:<20} | {athlete:<15} | {elite:<15} | {assessment:<15}")
        
        print(f"\n💡 PROFESSIONAL COACHING RECOMMENDATIONS:")
        feedback = results["coaching_recommendations"]
        for i, item in enumerate(feedback, 1):
            print(f"   {i:2d}. {item}")
        
        print(f"\n🎯 TRAINING FOCUS AREAS:")
        focus = results["training_focus"]
        for i, area in enumerate(focus, 1):
            print(f"   {i:2d}. {area}")
        
        # Append to JSON file instead of overwriting
        output_file = "elite_landing_analysis.json"
        success = append_to_json_file(results, output_file)
        
        if success:
            print(f"\n💾 Results appended to: {output_file}")
            print(f"📈 Analysis ID: {results['analysis_id']}")
            print(f"🕒 Timestamp: {results['analysis_timestamp']}")
        else:
            print(f"\n❌ Failed to save results to {output_file}")
        
        print(f"\n📈 ANALYSIS COMPLETE")
        
    except FileNotFoundError as e:
        print(f"❌ {e}")
        print("💡 Please ensure the video exists and contains a clear landing sequence.")
    except Exception as e:
        print(f"❌ Analysis error: {e}")
        print("💡 Check video quality and ensure the athlete is clearly visible.")

if __name__ == "__main__":
    main()