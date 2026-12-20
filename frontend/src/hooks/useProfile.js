import { useCallback, useState } from "react";
import { DEFAULT_PROFILE, PROFILES } from "@/lib/profiles";

const KEY = "pitchpulse:profile";

// The activity the person picked, remembered on this device.
export function useProfile() {
  const [profile, setProfile] = useState(() => {
    try {
      const saved = localStorage.getItem(KEY);
      return PROFILES.some((p) => p.id === saved) ? saved : DEFAULT_PROFILE;
    } catch {
      return DEFAULT_PROFILE; // storage blocked: still works for this visit
    }
  });
  const choose = useCallback((id) => {
    setProfile(id);
    try {
      localStorage.setItem(KEY, id);
    } catch {
      // not needed to work
    }
  }, []);
  return [profile, choose];
}
