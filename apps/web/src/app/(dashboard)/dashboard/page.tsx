import TopBar from '@/components/layout/TopBar';
import SummaryCards from '@/components/dashboard/SummaryCards';
import RecentMatches from '@/components/dashboard/RecentMatches';

export default function DashboardPage() {
  return (
    <div>
      <TopBar
        title="Dashboard"
        subtitle="Bid opportunity intelligence overview"
      />
      <div className="p-6 space-y-6">
        <SummaryCards />
        <RecentMatches />
      </div>
    </div>
  );
}
