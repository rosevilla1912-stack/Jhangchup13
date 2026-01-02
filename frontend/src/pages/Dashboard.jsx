import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { getDashboardStats, getEmailStatus } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { 
  BedDouble, 
  CalendarCheck, 
  Users, 
  DollarSign, 
  TrendingUp,
  ArrowRight,
  Clock,
  Mail,
  CheckCircle,
  Info
} from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [emailStatus, setEmailStatus] = useState(null);
  const { user } = useAuth();

  useEffect(() => {
    fetchStats();
    fetchEmailStatus();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await getDashboardStats();
      setStats(response.data);
    } catch (error) {
      console.error("Failed to fetch stats:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchEmailStatus = async () => {
    try {
      const response = await getEmailStatus();
      setEmailStatus(response.data);
    } catch (error) {
      console.error("Failed to fetch email status:", error);
    }
  };

  const statCards = [
    { 
      title: "Total Rooms", 
      value: stats?.rooms_count || 0, 
      icon: BedDouble, 
      color: "text-primary",
      bgColor: "bg-primary/10" 
    },
    { 
      title: "Active Bookings", 
      value: stats?.bookings_count || 0, 
      icon: CalendarCheck, 
      color: "text-accent",
      bgColor: "bg-accent/10" 
    },
    { 
      title: "Total Guests", 
      value: stats?.guests_count || 0, 
      icon: Users, 
      color: "text-chart-3",
      bgColor: "bg-chart-3/10" 
    },
    { 
      title: "Monthly Revenue", 
      value: `₹${(stats?.monthly_revenue || 0).toLocaleString('en-IN')}`, 
      icon: DollarSign, 
      color: "text-chart-5",
      bgColor: "bg-chart-5/10" 
    },
  ];

  // Mock chart data
  const chartData = [
    { name: "Mon", bookings: 4, revenue: 400 },
    { name: "Tue", bookings: 3, revenue: 300 },
    { name: "Wed", bookings: 5, revenue: 500 },
    { name: "Thu", bookings: 7, revenue: 700 },
    { name: "Fri", bookings: 6, revenue: 600 },
    { name: "Sat", bookings: 8, revenue: 800 },
    { name: "Sun", bookings: 9, revenue: 900 },
  ];

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric"
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="dashboard">
      {/* Email Notification Status Banner */}
      {emailStatus && (
        <Card className={emailStatus.configured ? "bg-green-50 border-green-200" : "bg-blue-50 border-blue-200"}>
          <CardContent className="p-4 flex items-center gap-3">
            {emailStatus.configured ? (
              <>
                <CheckCircle className="h-5 w-5 text-green-600" />
                <div>
                  <p className="font-medium text-green-800">Email Notifications Active</p>
                  <p className="text-sm text-green-700">
                    Booking confirmations will be sent to guests and owners automatically.
                  </p>
                </div>
              </>
            ) : (
              <>
                <Info className="h-5 w-5 text-blue-600" />
                <div>
                  <p className="font-medium text-blue-800">Email Notifications Available</p>
                  <p className="text-sm text-blue-700">
                    Add a Resend API key to send automatic booking confirmations. Get your key at{" "}
                    <a href="https://resend.com" target="_blank" rel="noopener noreferrer" className="underline font-medium">
                      resend.com
                    </a>
                  </p>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-muted-foreground mt-1">
            Welcome back, {user?.name}! Here's your property overview.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Badge variant="outline" className="gap-1 py-1.5 px-3">
            <TrendingUp className="h-3.5 w-3.5" />
            {stats?.occupancy_rate || 0}% Occupancy
          </Badge>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 lg:gap-6">
        {statCards.map((stat, i) => (
          <Card key={stat.title} className="card-hover animate-fade-in" style={{ animationDelay: `${i * 0.1}s` }}>
            <CardContent className="p-6">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-sm font-medium text-muted-foreground">{stat.title}</p>
                  <p className="text-3xl font-bold mt-2">{stat.value}</p>
                </div>
                <div className={`p-3 rounded-xl ${stat.bgColor}`}>
                  <stat.icon className={`h-5 w-5 ${stat.color}`} />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Charts & Lists */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Revenue Chart */}
        <Card className="lg:col-span-2">
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Weekly Overview</CardTitle>
              <Badge variant="secondary">This Week</Badge>
            </div>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: 'hsl(var(--muted-foreground))' }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fill: 'hsl(var(--muted-foreground))' }} />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: 'hsl(var(--card))', 
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px'
                    }} 
                  />
                  <Area 
                    type="monotone" 
                    dataKey="revenue" 
                    stroke="hsl(var(--primary))" 
                    strokeWidth={2}
                    fillOpacity={1} 
                    fill="url(#colorRevenue)" 
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Upcoming Bookings */}
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg">Upcoming Bookings</CardTitle>
              <Button variant="ghost" size="sm" asChild>
                <Link to="/bookings">
                  View all <ArrowRight className="ml-1 h-4 w-4" />
                </Link>
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {stats?.upcoming_bookings?.length > 0 ? (
                stats.upcoming_bookings.map((booking) => (
                  <div 
                    key={booking.id} 
                    className="flex items-center gap-3 p-3 rounded-lg bg-muted/30 hover:bg-muted/50 transition-colors"
                  >
                    <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                      <CalendarCheck className="h-5 w-5 text-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{booking.guest_name}</p>
                      <p className="text-sm text-muted-foreground flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {formatDate(booking.check_in)} - {formatDate(booking.check_out)}
                      </p>
                    </div>
                    <Badge variant={booking.status === "confirmed" ? "default" : "secondary"}>
                      {booking.status}
                    </Badge>
                  </div>
                ))
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <CalendarCheck className="h-10 w-10 mx-auto mb-2 opacity-50" />
                  <p>No upcoming bookings</p>
                  <Button variant="link" asChild className="mt-2">
                    <Link to="/bookings">Create a booking</Link>
                  </Button>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Quick Actions</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Button variant="outline" className="h-auto py-4 flex flex-col gap-2" asChild>
              <Link to="/rooms">
                <BedDouble className="h-5 w-5" />
                <span>Add Room</span>
              </Link>
            </Button>
            <Button variant="outline" className="h-auto py-4 flex flex-col gap-2" asChild>
              <Link to="/bookings">
                <CalendarCheck className="h-5 w-5" />
                <span>New Booking</span>
              </Link>
            </Button>
            <Button variant="outline" className="h-auto py-4 flex flex-col gap-2" asChild>
              <Link to="/invoices">
                <DollarSign className="h-5 w-5" />
                <span>Create Invoice</span>
              </Link>
            </Button>
            <Button variant="outline" className="h-auto py-4 flex flex-col gap-2" asChild>
              <Link to="/ota-connections">
                <TrendingUp className="h-5 w-5" />
                <span>Connect OTA</span>
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default Dashboard;
