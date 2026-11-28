"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import AchievementToaster from "./AchievementToaster";
import Sidebar from "./Sidebar";
import { useClassroom, useHydrated } from "@/lib/classroom";
import { applyStreakFreeze } from "@/lib/progress";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const hydrated = useHydrated();
  const { profile } = useClassroom();
  const isWelcome = pathname.startsWith("/welcome");
  const isTeacherPath = pathname.startsWith("/teacher");

  useEffect(() => {
    if (!hydrated) return;
    if (!profile && !isWelcome) router.replace("/welcome");
    else if (profile?.role === "teacher" && !isTeacherPath && !isWelcome) router.replace("/teacher");
    else if (profile?.role === "student" && isTeacherPath) router.replace("/");
  }, [hydrated, profile, isWelcome, isTeacherPath, router]);

  useEffect(() => {
    if (hydrated && profile?.role === "student") applyStreakFreeze();
  }, [hydrated, profile?.role]);

  if (!hydrated) return <div className="min-h-screen" />;

  if (isWelcome || !profile) {
    return <main className="min-h-screen">{children}</main>;
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar role={profile.role} name={profile.name} />
      <main className="min-w-0 flex-1 px-10 pb-20 pt-8">
        <div className="mx-auto max-w-[1180px]">{children}</div>
      </main>
      {profile.role === "student" && <AchievementToaster />}
    </div>
  );
}
