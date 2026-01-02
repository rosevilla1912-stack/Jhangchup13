import { useState, useEffect } from "react";
import { getCalendarBookings, getRooms } from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Calendar } from "../components/ui/calendar";
import { ChevronLeft, ChevronRight, CalendarDays } from "lucide-react";
import { format, startOfMonth, endOfMonth, addMonths, subMonths, isSameDay, isWithinInterval, parseISO } from "date-fns";

const CalendarPage = () => {
  const [currentDate, setCurrentDate] = useState(new Date());
  const [bookings, setBookings] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(null);

  useEffect(() => {
    fetchData();
  }, [currentDate]);

  const fetchData = async () => {
    try {
      const start = format(startOfMonth(currentDate), "yyyy-MM-dd");
      const end = format(endOfMonth(currentDate), "yyyy-MM-dd");
      
      const [bookingsRes, roomsRes] = await Promise.all([
        getCalendarBookings(start, end),
        getRooms()
      ]);
      
      setBookings(bookingsRes.data);
      setRooms(roomsRes.data);
    } catch (error) {
      toast.error("Failed to load calendar data");
    } finally {
      setLoading(false);
    }
  };

  const getRoomName = (roomId) => {
    const room = rooms.find(r => r.id === roomId);
    return room?.name || "Unknown";
  };

  const getBookingsForDate = (date) => {
    return bookings.filter(booking => {
      const checkIn = parseISO(booking.check_in);
      const checkOut = parseISO(booking.check_out);
      return isWithinInterval(date, { start: checkIn, end: checkOut }) ||
             isSameDay(date, checkIn) ||
             isSameDay(date, checkOut);
    });
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "confirmed": return "bg-green-500";
      case "pending": return "bg-yellow-500";
      case "cancelled": return "bg-red-500";
      default: return "bg-blue-500";
    }
  };

  const modifiers = {
    booked: (date) => getBookingsForDate(date).length > 0,
  };

  const modifiersStyles = {
    booked: {
      backgroundColor: "hsl(var(--primary) / 0.15)",
      borderRadius: "0",
    },
  };

  const selectedDateBookings = selectedDate ? getBookingsForDate(selectedDate) : [];

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="calendar-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Calendar</h1>
          <p className="text-muted-foreground mt-1">
            View and manage your booking calendar
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button 
            variant="outline" 
            size="icon"
            onClick={() => setCurrentDate(subMonths(currentDate, 1))}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="font-semibold min-w-[140px] text-center">
            {format(currentDate, "MMMM yyyy")}
          </span>
          <Button 
            variant="outline" 
            size="icon"
            onClick={() => setCurrentDate(addMonths(currentDate, 1))}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
          <Button 
            variant="outline"
            onClick={() => setCurrentDate(new Date())}
            className="ml-2"
          >
            Today
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Calendar */}
        <Card className="lg:col-span-2">
          <CardContent className="p-6">
            <Calendar
              mode="single"
              selected={selectedDate}
              onSelect={setSelectedDate}
              month={currentDate}
              onMonthChange={setCurrentDate}
              modifiers={modifiers}
              modifiersStyles={modifiersStyles}
              className="w-full"
              classNames={{
                months: "w-full",
                month: "w-full",
                table: "w-full border-collapse",
                head_row: "flex w-full",
                head_cell: "flex-1 text-muted-foreground font-normal text-sm py-2",
                row: "flex w-full",
                cell: "flex-1 text-center p-0 relative focus-within:relative focus-within:z-20",
                day: "h-12 w-full p-0 font-normal aria-selected:opacity-100 hover:bg-muted rounded-lg transition-colors",
                day_selected: "bg-primary text-primary-foreground hover:bg-primary hover:text-primary-foreground",
                day_today: "bg-accent text-accent-foreground font-semibold",
                day_outside: "text-muted-foreground opacity-50",
                day_disabled: "text-muted-foreground opacity-50",
              }}
            />
          </CardContent>
        </Card>

        {/* Selected Date Details */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CalendarDays className="h-5 w-5" />
              {selectedDate 
                ? format(selectedDate, "MMMM d, yyyy")
                : "Select a date"
              }
            </CardTitle>
          </CardHeader>
          <CardContent>
            {selectedDate ? (
              selectedDateBookings.length > 0 ? (
                <div className="space-y-4">
                  {selectedDateBookings.map((booking) => (
                    <div 
                      key={booking.id} 
                      className="p-4 rounded-lg bg-muted/30 border border-border/50"
                    >
                      <div className="flex items-start justify-between mb-2">
                        <div>
                          <p className="font-semibold">{booking.guest_name}</p>
                          <p className="text-sm text-muted-foreground">
                            {getRoomName(booking.room_id)}
                          </p>
                        </div>
                        <Badge className={`${getStatusColor(booking.status)} text-white`}>
                          {booking.status}
                        </Badge>
                      </div>
                      <div className="text-sm space-y-1">
                        <p>
                          <span className="text-muted-foreground">Check-in:</span>{" "}
                          {format(parseISO(booking.check_in), "MMM d")}
                        </p>
                        <p>
                          <span className="text-muted-foreground">Check-out:</span>{" "}
                          {format(parseISO(booking.check_out), "MMM d")}
                        </p>
                        <p>
                          <span className="text-muted-foreground">Guests:</span>{" "}
                          {booking.num_guests}
                        </p>
                        <p className="font-semibold mt-2">
                          ${booking.total_amount}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <CalendarDays className="h-10 w-10 mx-auto mb-2 opacity-50" />
                  <p>No bookings for this date</p>
                </div>
              )
            ) : (
              <div className="text-center py-8 text-muted-foreground">
                <CalendarDays className="h-10 w-10 mx-auto mb-2 opacity-50" />
                <p>Click on a date to view bookings</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Room Occupancy Overview */}
      <Card>
        <CardHeader>
          <CardTitle>Room Occupancy This Month</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {rooms.map((room) => {
              const roomBookings = bookings.filter(b => b.room_id === room.id);
              return (
                <div 
                  key={room.id}
                  className="p-4 rounded-lg bg-muted/30 border border-border/50"
                >
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-semibold">{room.name}</h4>
                    <Badge variant="outline">{room.room_type}</Badge>
                  </div>
                  <p className="text-sm text-muted-foreground mb-2">
                    {roomBookings.length} booking(s) this month
                  </p>
                  <div className="flex gap-1 flex-wrap">
                    {roomBookings.slice(0, 3).map((booking) => (
                      <Badge 
                        key={booking.id} 
                        className={`${getStatusColor(booking.status)} text-white text-xs`}
                      >
                        {format(parseISO(booking.check_in), "MMM d")}
                      </Badge>
                    ))}
                    {roomBookings.length > 3 && (
                      <Badge variant="secondary" className="text-xs">
                        +{roomBookings.length - 3} more
                      </Badge>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default CalendarPage;
