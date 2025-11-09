# backend/utils/true_gym_injury.py
"""
Thin wrapper around TrueGymnasticsInjuryDetector so the FastAPI app can call
a single function: analyze_true_injury(video_path) and get a JSON result.

Drop-in ready: no CLI/main here, just the class (as provided) + a cached singleton.
"""

from functools import lru_cache
from typing import Dict, List, Tuple, Any
from datetime import datetime
import warnings
import numpy as np
import mediapipe as mp
import cv2
import json
import os

warnings.filterwarnings("ignore")


class TrueGymnasticsInjuryDetector:
    def __init__(self):
        """Initialize true gymnastics-specific injury detection system."""
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
        )

        # Video-specific analysis state
        self.video_analysis = {}
        self.frame_landmarks = []
        self.movement_patterns = []

    def analyze_gymnastics_injuries(self, video_path: str) -> Dict:
        """True video-specific injury analysis."""
        print(f"🔍 Analyzing {os.path.basename(video_path)} for true injury risks...")

        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video not found: {video_path}")

        # Reset for new video
        self.video_analysis = {}
        self.frame_landmarks = []
        self.movement_patterns = []

        # Extract true biomechanical data
        true_data = self._extract_true_biomechanics(video_path)

        if not true_data or not true_data["frames"]:
            return self._get_default_results(video_path)

        print(f"📊 Analyzed {len(true_data['frames'])} frames with true movement detection")

        # Analyze true injury risks based on actual video content
        injury_risks = self._analyze_true_injury_risks(true_data)

        # Calculate true risk scores
        risk_scores = self._calculate_true_risk_scores(injury_risks, true_data)

        return self._compile_true_results(injury_risks, risk_scores, true_data, video_path)

    def _extract_true_biomechanics(self, video_path: str) -> Dict:
        """Extract true biomechanical data from video."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}

        true_data = {
            "frames": [],
            "true_angles": [],
            "true_velocities": [],
            "true_impacts": [],
            "movement_quality": [],
            "technique_issues": [],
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
                current_landmarks = self._extract_true_landmarks(results.pose_landmarks)
                self.frame_landmarks.append(current_landmarks)

                if prev_landmarks is not None:
                    frame_data = {
                        "timestamp": frame_count / fps,
                        "landmarks": current_landmarks,
                        "true_angles": self._calculate_true_angles(current_landmarks),
                        "true_velocities": self._calculate_true_velocities(
                            prev_landmarks, current_landmarks, fps
                        ),
                        "movement_type": self._detect_true_movement(
                            current_landmarks, prev_landmarks
                        ),
                        "balance_score": self._calculate_true_balance(current_landmarks),
                        "alignment_score": self._calculate_alignment(current_landmarks),
                    }

                    true_data["frames"].append(frame_data)
                    true_data["true_angles"].append(frame_data["true_angles"])
                    true_data["true_velocities"].append(frame_data["true_velocities"])

                    # Detect technique issues in real-time
                    technique_issues = self._detect_technique_issues(frame_data)
                    if technique_issues:
                        true_data["technique_issues"].extend(technique_issues)

                    # Analyze movement quality
                    movement_quality = self._analyze_movement_quality(frame_data)
                    true_data["movement_quality"].append(movement_quality)

                prev_landmarks = current_landmarks

            frame_count += 1
            if frame_count > 900:  # 30 seconds max
                break

        cap.release()

        # Analyze overall video patterns
        self._analyze_video_patterns(true_data)

        return true_data if true_data["frames"] else {}

    def _extract_true_landmarks(self, pose_landmarks) -> Dict:
        """Extract landmarks with true validation."""
        landmarks = {}
        for idx, landmark in enumerate(pose_landmarks.landmark):
            if landmark.visibility > 0.4:  # Lower threshold for more detection
                landmarks[idx] = {
                    "x": landmark.x,
                    "y": landmark.y,
                    "z": landmark.z,
                    "visibility": landmark.visibility,
                }
        return landmarks

    def _calculate_true_angles(self, landmarks: Dict) -> Dict:
        """Calculate true joint angles based on actual biomechanics."""
        angles = {}

        # TRUE SPINE CURVATURE ANALYSIS
        if all(j in landmarks for j in [11, 12, 23, 24]):
            shoulder_center = self._get_joint_center(landmarks, [11, 12])
            hip_center = self._get_joint_center(landmarks, [23, 24])

            # Calculate true spine curvature
            spine_vector = np.array(
                [hip_center[0] - shoulder_center[0], hip_center[1] - shoulder_center[1]]
            )
            vertical = np.array([0, -1])

            if np.linalg.norm(spine_vector) > 0.05:
                dot_product = np.dot(spine_vector, vertical)
                magnitude_product = np.linalg.norm(spine_vector) * np.linalg.norm(vertical)

                if abs(dot_product) <= magnitude_product:  # Avoid math errors
                    spine_angle = np.degrees(np.arccos(dot_product / magnitude_product))
                    # True spine extension calculation
                    angles["true_spine_extension"] = max(0, min(spine_angle - 170, 45.0))

        # TRUE SHOULDER ANALYSIS
        if all(j in landmarks for j in [11, 13, 15]):
            shoulder_angle = self._calculate_angle_3d(
                [landmarks[11]["x"], landmarks[11]["y"], landmarks[11]["z"]],
                [landmarks[13]["x"], landmarks[13]["y"], landmarks[13]["z"]],
                [landmarks[15]["x"], landmarks[15]["y"], landmarks[15]["z"]],
            )
            angles["true_shoulder_flexion"] = min(shoulder_angle, 190.0)

        # TRUE KNEE ANALYSIS
        if all(j in landmarks for j in [23, 25, 27]):
            knee_angle = self._calculate_angle_3d(
                [landmarks[23]["x"], landmarks[23]["y"], landmarks[23]["z"]],
                [landmarks[25]["x"], landmarks[25]["y"], landmarks[25]["z"]],
                [landmarks[27]["x"], landmarks[27]["y"], landmarks[27]["z"]],
            )
            angles["true_knee_flexion"] = knee_angle

            # Calculate true valgus
            valgus = self._calculate_true_valgus(landmarks, 23, 25, 27)
            angles["true_knee_valgus"] = min(valgus, 30.0)

        # TRUE ANKLE ANALYSIS
        if all(j in landmarks for j in [25, 27, 31]):
            ankle_angle = self._calculate_angle_3d(
                [landmarks[25]["x"], landmarks[25]["y"], landmarks[25]["z"]],
                [landmarks[27]["x"], landmarks[27]["y"], landmarks[27]["z"]],
                [landmarks[31]["x"], landmarks[31]["y"], landmarks[31]["z"]],
            )
            angles["true_ankle_dorsiflexion"] = ankle_angle

        return angles

    def _calculate_angle_3d(self, a: List[float], b: List[float], c: List[float]) -> float:
        """Calculate 3D angle between three points."""
        try:
            a = np.array(a)
            b = np.array(b)
            c = np.array(c)

            ba = a - b
            bc = c - b

            ba_norm = np.linalg.norm(ba)
            bc_norm = np.linalg.norm(bc)

            if ba_norm == 0 or bc_norm == 0:
                return 180.0

            cosine_angle = np.dot(ba, bc) / (ba_norm * bc_norm)
            cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
            angle = np.degrees(np.arccos(cosine_angle))

            return angle
        except Exception:
            return 180.0

    def _calculate_true_valgus(self, landmarks: Dict, hip: int, knee: int, ankle: int) -> float:
        """Calculate true knee valgus based on 3D biomechanics."""
        try:
            hip_pos = np.array(
                [landmarks[hip]["x"], landmarks[hip]["y"], landmarks[hip]["z"]]
            )
            knee_pos = np.array(
                [landmarks[knee]["x"], landmarks[knee]["y"], landmarks[knee]["z"]]
            )
            ankle_pos = np.array(
                [landmarks[ankle]["x"], landmarks[ankle]["y"], landmarks[ankle]["z"]]
            )

            # Calculate vectors
            thigh_vector = knee_pos - hip_pos
            shank_vector = ankle_pos - knee_pos

            # Project to frontal plane (x-z plane for valgus)
            thigh_frontal = np.array([thigh_vector[0], thigh_vector[2]])
            shank_frontal = np.array([shank_vector[0], shank_vector[2]])

            if np.linalg.norm(thigh_frontal) > 0.01 and np.linalg.norm(shank_frontal) > 0.01:
                # Calculate angle between projected vectors
                dot_product = np.dot(thigh_frontal, shank_frontal)
                magnitudes = np.linalg.norm(thigh_frontal) * np.linalg.norm(shank_frontal)

                if abs(dot_product) <= magnitudes:
                    angle = np.degrees(np.arccos(dot_product / magnitudes))
                    # Valgus is the deviation from 180 degrees
                    valgus = abs(180 - angle)
                    return min(valgus, 45.0)
        except Exception:
            pass
        return 0.0

    def _calculate_true_velocities(
        self, prev_landmarks: Dict, current_landmarks: Dict, fps: float
    ) -> Dict:
        """Calculate true movement velocities."""
        velocities = {}

        key_joints = {
            "shoulders": [11, 12],
            "hips": [23, 24],
            "knees": [25, 26],
            "ankles": [27, 28],
        }

        for joint_group, joint_ids in key_joints.items():
            group_velocities = []
            for jid in joint_ids:
                if jid in prev_landmarks and jid in current_landmarks:
                    # 3D distance calculation
                    prev_pos = np.array(
                        [
                            prev_landmarks[jid]["x"],
                            prev_landmarks[jid]["y"],
                            prev_landmarks[jid]["z"],
                        ]
                    )
                    curr_pos = np.array(
                        [
                            current_landmarks[jid]["x"],
                            current_landmarks[jid]["y"],
                            current_landmarks[jid]["z"],
                        ]
                    )

                    distance = np.linalg.norm(curr_pos - prev_pos)
                    velocity = distance * fps
                    group_velocities.append(velocity)

            if group_velocities:
                velocities[joint_group] = np.percentile(
                    group_velocities, 75
                )  # Use 75th percentile for true intensity

        velocities["overall_intensity"] = np.median(list(velocities.values())) if velocities else 0.0
        return velocities

    def _detect_true_movement(self, current_landmarks: Dict, prev_landmarks: Dict) -> str:
        """Detect true gymnastics movements."""
        # Analyze body position and movement patterns
        body_verticality = self._calculate_body_verticality(current_landmarks)
        movement_speed = self._calculate_movement_speed(current_landmarks, prev_landmarks)

        # Detect specific gymnastics elements
        if self._is_true_support(current_landmarks):
            return "support"
        elif self._is_true_landing(current_landmarks, movement_speed):
            return "landing"
        elif self._is_true_flight(current_landmarks, movement_speed):
            return "flight"
        elif body_verticality < 0.3:
            return "inversion"
        elif movement_speed > 2.0:
            return "tumbling"
        else:
            return "transition"

    def _calculate_body_verticality(self, landmarks: Dict) -> float:
        """Calculate how vertical the body is."""
        if all(j in landmarks for j in [11, 12, 23, 24]):
            shoulder_center = self._get_joint_center(landmarks, [11, 12])
            hip_center = self._get_joint_center(landmarks, [23, 24])

            body_vector = np.array([hip_center[0] - shoulder_center[0], hip_center[1] - shoulder_center[1]])
            vertical = np.array([0, -1])

            if np.linalg.norm(body_vector) > 0:
                cosine = abs(
                    np.dot(body_vector, vertical)
                    / (np.linalg.norm(body_vector) * np.linalg.norm(vertical))
                )
                return min(cosine, 1.0)
        return 0.5

    def _calculate_movement_speed(self, current: Dict, prev: Dict) -> float:
        """Calculate true movement speed."""
        key_joints = [11, 12, 23, 24, 25, 26, 27, 28]
        speeds = []

        for jid in key_joints:
            if jid in current and jid in prev:
                curr_pos = np.array([current[jid]["x"], current[jid]["y"]])
                prev_pos = np.array([prev[jid]["x"], prev[jid]["y"]])
                distance = np.linalg.norm(curr_pos - prev_pos)
                speeds.append(distance)

        return np.median(speeds) * 30.0 if speeds else 0.0  # Assume 30fps

    def _is_true_support(self, landmarks: Dict) -> bool:
        """Detect true support phases (handstands, etc.)."""
        if all(j in landmarks for j in [15, 16, 11, 12]):
            shoulder_y = self._get_joint_center(landmarks, [11, 12])[1]
            hand_y = self._get_joint_center(landmarks, [15, 16])[1]
            return hand_y < shoulder_y - 0.1  # Hands significantly above shoulders
        return False

    def _is_true_landing(self, landmarks: Dict, speed: float) -> bool:
        """Detect true landing phases."""
        if all(j in landmarks for j in [27, 28]):
            # Check if feet are low and speed is decreasing (would need previous frames)
            ankle_y = self._get_joint_center(landmarks, [27, 28])[1]
            return ankle_y > 0.7 and speed > 1.5
        return False

    def _is_true_flight(self, landmarks: Dict, speed: float) -> bool:
        """Detect flight phases (jumps, saltos)."""
        if all(j in landmarks for j in [27, 28]):
            ankle_y = self._get_joint_center(landmarks, [27, 28])[1]
            return ankle_y < 0.5 and speed > 2.0
        return False

    def _calculate_true_balance(self, landmarks: Dict) -> float:
        """Calculate true balance score."""
        if all(j in landmarks for j in [27, 28, 29, 30, 31, 32]):
            left_foot = self._get_joint_center(landmarks, [27, 29, 31])
            right_foot = self._get_joint_center(landmarks, [28, 30, 32])
            com = self._calculate_center_of_mass(landmarks)

            base_width = abs(left_foot[0] - right_foot[0])
            if base_width > 0.1:
                com_to_left = abs(com[0] - left_foot[0])
                com_to_right = abs(com[0] - right_foot[0])
                min_distance = min(com_to_left, com_to_right)
                balance = min_distance / (base_width / 2)
                return max(0.1, min(balance, 1.0))
        return 0.5

    def _calculate_alignment(self, landmarks: Dict) -> float:
        """Calculate body alignment score."""
        alignment_issues = 0
        total_checks = 0

        # Shoulder-hip alignment
        if all(j in landmarks for j in [11, 12, 23, 24]):
            shoulder_center = self._get_joint_center(landmarks, [11, 12])
            hip_center = self._get_joint_center(landmarks, [23, 24])
            shoulder_hip_offset = abs(shoulder_center[0] - hip_center[0])
            if shoulder_hip_offset > 0.05:
                alignment_issues += 1
            total_checks += 1

        # Knee-foot alignment
        if all(j in landmarks for j in [25, 27, 26, 28]):
            left_knee = [landmarks[25]["x"], landmarks[25]["y"]]
            left_ankle = [landmarks[27]["x"], landmarks[27]["y"]]
            left_alignment = abs(left_knee[0] - left_ankle[0])

            right_knee = [landmarks[26]["x"], landmarks[26]["y"]]
            right_ankle = [landmarks[28]["x"], landmarks[28]["y"]]
            right_alignment = abs(right_knee[0] - right_ankle[0])

            if left_alignment > 0.03 or right_alignment > 0.03:
                alignment_issues += 1
            total_checks += 1

        return 1.0 - (alignment_issues / total_checks) if total_checks > 0 else 1.0

    def _detect_technique_issues(self, frame_data: Dict) -> List[str]:
        """Detect specific technique issues."""
        issues = []
        angles = frame_data["true_angles"]

        # Spine issues
        if angles.get("true_spine_extension", 0) > 25:
            issues.append("excessive_spine_extension")

        # Knee issues
        if angles.get("true_knee_valgus", 0) > 10:
            issues.append("knee_valgus")

        # Shoulder issues
        if angles.get("true_shoulder_flexion", 0) > 175:
            issues.append("extreme_shoulder_flexion")

        # Balance issues
        if frame_data["balance_score"] < 0.3:
            issues.append("poor_balance")

        # Alignment issues
        if frame_data["alignment_score"] < 0.7:
            issues.append("body_misalignment")

        return issues

    def _analyze_movement_quality(self, frame_data: Dict) -> Dict:
        """Analyze quality of current movement."""
        quality = {"smoothness": 1.0, "control": 1.0, "technique": 1.0}

        # Analyze velocities for smoothness
        velocities = frame_data["true_velocities"]
        if velocities:
            max_vel = max(velocities.values())
            if max_vel > 5.0:
                quality["smoothness"] = max(0.3, 1.0 - (max_vel - 3.0) / 10.0)

        # Analyze balance for control
        quality["control"] = frame_data["balance_score"]

        # Analyze alignment for technique
        quality["technique"] = frame_data["alignment_score"]

        return quality

    def _analyze_video_patterns(self, true_data: Dict):
        """Analyze overall video patterns for true risk assessment."""
        frames = true_data["frames"]
        if not frames:
            return

        # Extract key metrics across all frames
        spine_extensions = [f["true_angles"].get("true_spine_extension", 0) for f in frames]
        knee_valgus_values = [f["true_angles"].get("true_knee_valgus", 0) for f in frames]
        shoulder_flexions = [f["true_angles"].get("true_shoulder_flexion", 0) for f in frames]
        balance_scores = [f["balance_score"] for f in frames]
        movement_types = [f["movement_type"] for f in frames]

        # Calculate video-specific characteristics
        self.video_analysis = {
            "max_spine_extension": max(spine_extensions) if spine_extensions else 0,
            "max_knee_valgus": max(knee_valgus_values) if knee_valgus_values else 0,
            "max_shoulder_flexion": max(shoulder_flexions) if shoulder_flexions else 0,
            "avg_balance": np.mean(balance_scores) if balance_scores else 0.5,
            "movement_distribution": {
                movement: movement_types.count(movement) for movement in set(movement_types)
            },
            "technique_issues": len(true_data["technique_issues"]),
            "intensity_level": self._calculate_intensity_level(frames),
        }

    def _calculate_intensity_level(self, frames: List[Dict]) -> str:
        """Calculate true intensity level based on actual movements."""
        if not frames:
            return "low"

        max_velocities = [max(f["true_velocities"].values()) if f["true_velocities"] else 0 for f in frames]
        avg_max_velocity = np.mean(max_velocities)

        if avg_max_velocity > 3.0:
            return "high"
        elif avg_max_velocity > 1.5:
            return "medium"
        else:
            return "low"

    def _analyze_true_injury_risks(self, true_data: Dict) -> Dict:
        """Analyze true injury risks based on actual video content."""
        risks = {}

        # Use video-specific analysis for true risk assessment
        risks["lumbar_spondylosis"] = self._assess_true_lumbar_risk()
        risks["shoulder_labral_tear"] = self._assess_true_shoulder_risk()
        risks["elbow_hyperextension"] = self._assess_true_elbow_risk()
        risks["wrist_sprain"] = self._assess_true_wrist_risk()
        risks["knee_acl_mcl"] = self._assess_true_knee_risk()
        risks["ankle_sprain"] = self._assess_true_ankle_risk()
        risks["achilles_tendonitis"] = self._assess_true_achilles_risk()

        return risks

    def _assess_true_lumbar_risk(self) -> Dict:
        """Assess true lumbar risk based on actual video."""
        risk_factors = []
        probability = 0.0

        max_extension = self.video_analysis["max_spine_extension"]
        intensity = self.video_analysis["intensity_level"]

        if max_extension > 20:
            severity = min((max_extension - 15) / 20, 1.0)
            risk_factors.append(f"Spine extension: {max_extension:.1f}°")
            probability += severity * 0.6

        # Consider movement types
        movements = self.video_analysis["movement_distribution"]
        back_elements = movements.get("inversion", 0) + movements.get("flight", 0)
        if back_elements > 10:
            risk_factors.append(f"Back-intensive elements: {back_elements}")
            probability += min(back_elements / 30, 0.4)

        # Adjust for intensity
        if intensity == "high":
            probability *= 1.2

        probability = min(probability, 0.9)
        risk_level = "HIGH" if probability > 0.6 else "MODERATE" if probability > 0.3 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_shoulder_risk(self) -> Dict:
        """Assess true shoulder risk based on actual video."""
        risk_factors = []
        probability = 0.0

        max_flexion = self.video_analysis["max_shoulder_flexion"]
        support_count = self.video_analysis["movement_distribution"].get("support", 0)

        if max_flexion > 170:
            severity = min((max_flexion - 160) / 30, 1.0)
            risk_factors.append(f"Shoulder flexion: {max_flexion:.1f}°")
            probability += severity * 0.5

        if support_count > 5:
            risk_factors.append(f"Support phases: {support_count}")
            probability += min(support_count / 20, 0.4)

        probability = min(probability, 0.8)
        risk_level = "HIGH" if probability > 0.5 else "MODERATE" if probability > 0.2 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_elbow_risk(self) -> Dict:
        """Assess true elbow risk based on actual video."""
        # For now, base on support phases and intensity
        risk_factors = []
        probability = 0.0

        support_count = self.video_analysis["movement_distribution"].get("support", 0)
        intensity = self.video_analysis["intensity_level"]

        if support_count > 8:
            risk_factors.append(f"Elbow loading in {support_count} supports")
            probability += min(support_count / 25, 0.7)

        if intensity == "high":
            probability *= 1.3

        probability = min(probability, 0.7)
        risk_level = "HIGH" if probability > 0.5 else "MODERATE" if probability > 0.2 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_wrist_risk(self) -> Dict:
        """Assess true wrist risk based on actual video."""
        risk_factors = []
        probability = 0.0

        support_count = self.video_analysis["movement_distribution"].get("support", 0)
        technique_issues = self.video_analysis["technique_issues"]

        if support_count > 5:
            risk_factors.append(f"Wrist loading: {support_count} supports")
            probability += min(support_count / 15, 0.6)

        if technique_issues > 10:
            risk_factors.append(f"Technique issues: {technique_issues}")
            probability += min(technique_issues / 30, 0.3)

        probability = min(probability, 0.8)
        risk_level = "HIGH" if probability > 0.5 else "MODERATE" if probability > 0.2 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_knee_risk(self) -> Dict:
        """Assess true knee risk based on actual video."""
        risk_factors = []
        probability = 0.0

        max_valgus = self.video_analysis["max_knee_valgus"]
        landing_count = self.video_analysis["movement_distribution"].get("landing", 0)
        intensity = self.video_analysis["intensity_level"]

        if max_valgus > 8:
            severity = min(max_valgus / 20, 1.0)
            risk_factors.append(f"Knee valgus: {max_valgus:.1f}°")
            probability += severity * 0.7

        if landing_count > 3:
            risk_factors.append(f"High-impact landings: {landing_count}")
            probability += min(landing_count / 10, 0.4)

        if intensity == "high":
            probability *= 1.2

        probability = min(probability, 0.9)
        risk_level = "HIGH" if probability > 0.6 else "MODERATE" if probability > 0.3 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_ankle_risk(self) -> Dict:
        """Assess true ankle risk based on actual video."""
        risk_factors = []
        probability = 0.0

        avg_balance = self.video_analysis["avg_balance"]
        landing_count = self.video_analysis["movement_distribution"].get("landing", 0)
        technique_issues = self.video_analysis["technique_issues"]

        if avg_balance < 0.4:
            risk_factors.append(f"Poor balance: {avg_balance:.2f}")
            probability += (0.6 - avg_balance) * 2.0

        if landing_count > 5:
            risk_factors.append(f"Landings: {landing_count}")
            probability += min(landing_count / 15, 0.4)

        if technique_issues > 5:
            probability += min(technique_issues / 20, 0.3)

        probability = min(probability, 0.8)
        risk_level = "HIGH" if probability > 0.5 else "MODERATE" if probability > 0.2 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _assess_true_achilles_risk(self) -> Dict:
        """Assess true achilles risk based on actual video."""
        risk_factors = []
        probability = 0.0

        jump_count = self.video_analysis["movement_distribution"].get("flight", 0)
        landing_count = self.video_analysis["movement_distribution"].get("landing", 0)
        intensity = self.video_analysis["intensity_level"]

        explosive_movements = jump_count + landing_count
        if explosive_movements > 8:
            risk_factors.append(f"Explosive movements: {explosive_movements}")
            probability += min(explosive_movements / 25, 0.6)

        if intensity == "high":
            probability *= 1.3

        probability = min(probability, 0.7)
        risk_level = "MODERATE" if probability > 0.3 else "LOW"

        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "probability": round(probability, 3),
        }

    def _calculate_true_risk_scores(self, injury_risks: Dict, true_data: Dict) -> Dict:
        """Calculate true risk scores based on video content."""
        high_risks = sum([1 for risk in injury_risks.values() if risk["risk_level"] == "HIGH"])
        moderate_risks = sum([1 for risk in injury_risks.values() if risk["risk_level"] == "MODERATE"])

        # Calculate weighted risk based on actual video intensity and issues
        total_risk = sum([risk["probability"] for risk in injury_risks.values()])
        avg_risk = total_risk / len(injury_risks) if injury_risks else 0.0

        # Adjust for video intensity
        intensity = self.video_analysis.get("intensity_level", "low")
        if intensity == "high":
            avg_risk *= 1.3
        elif intensity == "medium":
            avg_risk *= 1.1

        # Adjust for technique issues
        technique_issues = self.video_analysis.get("technique_issues", 0)
        avg_risk *= (1.0 + min(technique_issues / 50, 0.5))

        overall_risk = min(avg_risk, 1.0)

        # True risk classification
        if overall_risk >= 0.7 or high_risks >= 3:
            overall_level = "🚨 HIGH RISK"
        elif overall_risk >= 0.5 or high_risks >= 2 or (high_risks + moderate_risks) >= 4:
            overall_level = "⚠️ MODERATE RISK"
        elif overall_risk >= 0.3 or moderate_risks >= 2:
            overall_level = "📗 LOW RISK"
        else:
            overall_level = "✅ MINIMAL RISK"

        return {
            "overall_risk_score": round(overall_risk, 3),
            "overall_risk_level": overall_level,
            "high_risk_count": high_risks,
            "moderate_risk_count": moderate_risks,
            "total_risks_identified": high_risks + moderate_risks,
            "video_intensity": intensity,
            "technique_issues": technique_issues,
        }

    def _get_default_results(self, video_path: str) -> Dict:
        """Return default results."""
        video_name = os.path.basename(video_path)
        analysis_id = f"{video_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        return {
            "analysis_id": analysis_id,
            "video_file": video_name,
            "analysis_timestamp": datetime.now().isoformat(),
            "injury_risk_assessment": {
                "overall_risk_score": 0.0,
                "overall_risk_level": "🔍 INSUFFICIENT DATA",
                "high_risk_count": 0,
                "moderate_risk_count": 0,
                "total_risks_identified": 0,
            },
            "detailed_risks": {},
            "analysis_metadata": {
                "data_quality": "LOW",
                "frames_analyzed": 0,
                "version": "3.0",
            },
        }

    def _compile_true_results(
        self, injury_risks: Dict, risk_scores: Dict, true_data: Dict, video_path: str
    ) -> Dict:
        """Compile true results package."""
        video_name = os.path.basename(video_path)
        analysis_id = f"{video_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        return {
            "analysis_id": analysis_id,
            "video_file": video_name,
            "analysis_timestamp": datetime.now().isoformat(),
            "video_analysis": self.video_analysis,
            "injury_risk_assessment": risk_scores,
            "detailed_risks": injury_risks,
            "analysis_metadata": {
                "data_quality": "HIGH" if true_data.get("frames") else "LOW",
                "frames_analyzed": len(true_data.get("frames", [])),
                "movement_duration": true_data["frames"][-1]["timestamp"] if true_data.get("frames") else 0,
                "version": "3.0",
            },
        }

    def _get_joint_center(self, landmarks: Dict, joint_ids: List[int]) -> Tuple[float, float]:
        """Calculate center of multiple joints."""
        x_coords = [landmarks[jid]["x"] for jid in joint_ids if jid in landmarks]
        y_coords = [landmarks[jid]["y"] for jid in joint_ids if jid in landmarks]

        if x_coords and y_coords:
            return float(np.mean(x_coords)), float(np.mean(y_coords))
        return 0.5, 0.5

    def _calculate_center_of_mass(self, landmarks: Dict) -> np.ndarray:
        """Calculate center of mass."""
        key_joints = [11, 12, 23, 24, 25, 26, 27, 28]
        points = []
        for joint in key_joints:
            if joint in landmarks:
                points.append([landmarks[joint]["x"], landmarks[joint]["y"]])

        return np.mean(points, axis=0) if points else np.array([0.5, 0.5])


# ------------- Public wrapper API for FastAPI ------------- #

@lru_cache(maxsize=1)
def _singleton() -> TrueGymnasticsInjuryDetector:
    """Keep one instance around to avoid reinitializing MediaPipe graphs per call."""
    return TrueGymnasticsInjuryDetector()


def analyze_true_injury(video_path: str) -> Dict[str, Any]:
    """
    Thin wrapper used by FastAPI endpoint.

    Example:
        from utils.true_gym_injury import analyze_true_injury
        result = analyze_true_injury("videos/gym1.mp4")
    """
    return _singleton().analyze_gymnastics_injuries(video_path)


__all__ = ["analyze_true_injury", "TrueGymnasticsInjuryDetector"]
