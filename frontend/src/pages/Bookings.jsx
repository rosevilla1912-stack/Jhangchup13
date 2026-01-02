import { useState, useEffect } from "react";
import { getBookings, getRooms, createBooking, updateBooking, deleteBooking, getProperties } from "../lib/api";
import { sendBookingWhatsApp } from "../lib/whatsapp";
import { useAuth } from "../contexts/AuthContext";
import { toast } from "sonner";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { Badge } from "../components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "../components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "../components/ui/table";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "../components/ui/tooltip";
import { Plus, CalendarCheck, Edit, Trash2, MessageCircle } from "lucide-react";

const sources = ["direct", "airbnb", "booking", "expedia", "other"];

const Bookings = () => {
  const [bookings, setBookings] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [activeProperty, setActiveProperty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [filterStatus, setFilterStatus] = useState("all");
  const { activePropertyId } = useAuth();
  const [formData, setFormData] = useState({
    room_id: "",
    guest_name: "",
    guest_email: "",
    guest_phone: "",
    check_in: "",
    check_out: "",
    num_guests: 1,
    special_requests: "",
    source: "direct",
    total_amount: 0
  });

  useEffect(() => {
    fetchData();
  }, [activePropertyId]);

  const fetchData = async () => {
    try {
      const [bookingsRes, roomsRes, propertiesRes] = await Promise.all([
        getBookings(),
        getRooms(),
        getProperties()
      ]);
      setBookings(bookingsRes.data);
      setRooms(roomsRes.data);
      
      // Get active property info
      const activeProp = propertiesRes.data.properties?.find(p => p.id === activePropertyId);
      setActiveProperty(activeProp);
    } catch (error) {
      toast.error("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  const handleSendWhatsApp = (booking) => {
    if (!booking.guest_phone) {
      toast.error("Guest phone number is required for WhatsApp");
      return;
    }
    
    const roomName = getRoomName(booking.room_id);
    const propertyName = activeProperty?.name || "Your Property";
    
    const result = sendBookingWhatsApp(booking, roomName, propertyName, booking.guest_phone);
    
    if (result.success) {
      toast.success("Opening WhatsApp...");
    } else {
      toast.error(result.error || "Failed to open WhatsApp");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (selectedBooking) {
        await updateBooking(selectedBooking.id, {
          status: formData.status,
          guest_name: formData.guest_name,
          guest_email: formData.guest_email,
          guest_phone: formData.guest_phone,
          special_requests: formData.special_requests,
          total_amount: formData.total_amount
        });
        toast.success("Booking updated successfully");
      } else {
        await createBooking(formData);
        toast.success("Booking created successfully");
      }
      fetchData();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save booking");
    }
  };

  const handleEdit = (booking) => {
    setSelectedBooking(booking);
    setFormData({
      room_id: booking.room_id,
      guest_name: booking.guest_name,
      guest_email: booking.guest_email,
      guest_phone: booking.guest_phone || "",
      check_in: booking.check_in,
      check_out: booking.check_out,
      num_guests: booking.num_guests,
      special_requests: booking.special_requests || "",
      source: booking.source,
      total_amount: booking.total_amount,
      status: booking.status
    });
    setDialogOpen(true);
  };

  const handleDelete = async () => {
    try {
      await deleteBooking(selectedBooking.id);
      toast.success("Booking deleted successfully");
      fetchData();
    } catch (error) {
      toast.error("Failed to delete booking");
    } finally {
      setDeleteDialogOpen(false);
      setSelectedBooking(null);
    }
  };

  const resetForm = () => {
    setSelectedBooking(null);
    setFormData({
      room_id: "",
      guest_name: "",
      guest_email: "",
      guest_phone: "",
      check_in: "",
      check_out: "",
      num_guests: 1,
      special_requests: "",
      source: "direct",
      total_amount: 0
    });
  };

  const calculateNights = () => {
    if (formData.check_in && formData.check_out) {
      const start = new Date(formData.check_in);
      const end = new Date(formData.check_out);
      const nights = Math.ceil((end - start) / (1000 * 60 * 60 * 24));
      return nights > 0 ? nights : 0;
    }
    return 0;
  };

  const calculateTotal = () => {
    const nights = calculateNights();
    const room = rooms.find(r => r.id === formData.room_id);
    if (room && nights > 0) {
      return nights * room.base_rate;
    }
    return 0;
  };

  useEffect(() => {
    if (!selectedBooking && formData.room_id) {
      setFormData(prev => ({ ...prev, total_amount: calculateTotal() }));
    }
  }, [formData.room_id, formData.check_in, formData.check_out]);

  const getRoomName = (roomId) => {
    const room = rooms.find(r => r.id === roomId);
    return room?.name || "Unknown";
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "confirmed": return "bg-green-100 text-green-700";
      case "pending": return "bg-yellow-100 text-yellow-700";
      case "cancelled": return "bg-red-100 text-red-700";
      case "completed": return "bg-blue-100 text-blue-700";
      default: return "bg-gray-100 text-gray-700";
    }
  };

  const getSourceColor = (source) => {
    switch (source) {
      case "airbnb": return "bg-rose-100 text-rose-700";
      case "booking": return "bg-blue-100 text-blue-700";
      case "expedia": return "bg-yellow-100 text-yellow-700";
      default: return "bg-primary/10 text-primary";
    }
  };

  const filteredBookings = filterStatus === "all" 
    ? bookings 
    : bookings.filter(b => b.status === filterStatus);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="bookings-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Bookings</h1>
          <p className="text-muted-foreground mt-1">
            Manage all your property bookings
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={filterStatus} onValueChange={setFilterStatus}>
            <SelectTrigger className="w-[140px]">
              <SelectValue placeholder="Filter" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="confirmed">Confirmed</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="cancelled">Cancelled</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
            </SelectContent>
          </Select>
          <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button className="rounded-full gap-2" data-testid="add-booking-btn">
                <Plus className="h-4 w-4" />
                New Booking
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>{selectedBooking ? "Edit Booking" : "Create Booking"}</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4 mt-4">
                {!selectedBooking && (
                  <div className="space-y-2">
                    <Label>Room</Label>
                    <Select
                      value={formData.room_id}
                      onValueChange={(value) => setFormData({ ...formData, room_id: value })}
                      required
                    >
                      <SelectTrigger data-testid="booking-room-select">
                        <SelectValue placeholder="Select room" />
                      </SelectTrigger>
                      <SelectContent>
                        {rooms.map(room => (
                          <SelectItem key={room.id} value={room.id}>
                            {room.name} - ₹{room.base_rate}/night
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="guest_name">Guest Name</Label>
                    <Input
                      id="guest_name"
                      value={formData.guest_name}
                      onChange={(e) => setFormData({ ...formData, guest_name: e.target.value })}
                      required
                      data-testid="booking-guest-name"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="guest_email">Guest Email</Label>
                    <Input
                      id="guest_email"
                      type="email"
                      value={formData.guest_email}
                      onChange={(e) => setFormData({ ...formData, guest_email: e.target.value })}
                      required
                      data-testid="booking-guest-email"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="guest_phone">Phone (Optional)</Label>
                    <Input
                      id="guest_phone"
                      value={formData.guest_phone}
                      onChange={(e) => setFormData({ ...formData, guest_phone: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="num_guests">Guests</Label>
                    <Input
                      id="num_guests"
                      type="number"
                      min="1"
                      value={formData.num_guests}
                      onChange={(e) => setFormData({ ...formData, num_guests: parseInt(e.target.value) })}
                    />
                  </div>
                </div>
                {!selectedBooking && (
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="check_in">Check-in</Label>
                      <Input
                        id="check_in"
                        type="date"
                        value={formData.check_in}
                        onChange={(e) => setFormData({ ...formData, check_in: e.target.value })}
                        required
                        data-testid="booking-checkin"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="check_out">Check-out</Label>
                      <Input
                        id="check_out"
                        type="date"
                        value={formData.check_out}
                        onChange={(e) => setFormData({ ...formData, check_out: e.target.value })}
                        required
                        data-testid="booking-checkout"
                      />
                    </div>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Source</Label>
                    <Select
                      value={formData.source}
                      onValueChange={(value) => setFormData({ ...formData, source: value })}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {sources.map(source => (
                          <SelectItem key={source} value={source} className="capitalize">
                            {source}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  {selectedBooking && (
                    <div className="space-y-2">
                      <Label>Status</Label>
                      <Select
                        value={formData.status}
                        onValueChange={(value) => setFormData({ ...formData, status: value })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="pending">Pending</SelectItem>
                          <SelectItem value="confirmed">Confirmed</SelectItem>
                          <SelectItem value="cancelled">Cancelled</SelectItem>
                          <SelectItem value="completed">Completed</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="total_amount">Total Amount (₹)</Label>
                  <Input
                    id="total_amount"
                    type="number"
                    min="0"
                    step="0.01"
                    value={formData.total_amount}
                    onChange={(e) => setFormData({ ...formData, total_amount: parseFloat(e.target.value) })}
                    required
                    data-testid="booking-amount"
                  />
                  {!selectedBooking && calculateNights() > 0 && (
                    <p className="text-sm text-muted-foreground">
                      {calculateNights()} night(s) suggested
                    </p>
                  )}
                </div>
                <div className="space-y-2">
                  <Label htmlFor="special_requests">Special Requests</Label>
                  <Textarea
                    id="special_requests"
                    value={formData.special_requests}
                    onChange={(e) => setFormData({ ...formData, special_requests: e.target.value })}
                    rows={3}
                  />
                </div>
                <div className="flex justify-end gap-3 pt-4">
                  <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" data-testid="booking-submit-btn">
                    {selectedBooking ? "Update" : "Create"} Booking
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Bookings Table */}
      {filteredBookings.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <CalendarCheck className="h-16 w-16 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No bookings yet</h3>
            <p className="text-muted-foreground mb-4">Create your first booking to get started</p>
            <Button onClick={() => setDialogOpen(true)} className="rounded-full gap-2">
              <Plus className="h-4 w-4" />
              New Booking
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Guest</TableHead>
                  <TableHead>Room</TableHead>
                  <TableHead>Check-in</TableHead>
                  <TableHead>Check-out</TableHead>
                  <TableHead>Source</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredBookings.map((booking) => (
                  <TableRow key={booking.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium">{booking.guest_name}</p>
                        <p className="text-sm text-muted-foreground">{booking.guest_email}</p>
                      </div>
                    </TableCell>
                    <TableCell>{getRoomName(booking.room_id)}</TableCell>
                    <TableCell>{new Date(booking.check_in).toLocaleDateString()}</TableCell>
                    <TableCell>{new Date(booking.check_out).toLocaleDateString()}</TableCell>
                    <TableCell>
                      <Badge className={getSourceColor(booking.source)}>
                        {booking.source}
                      </Badge>
                    </TableCell>
                    <TableCell>₹{booking.total_amount}</TableCell>
                    <TableCell>
                      <Badge className={getStatusColor(booking.status)}>
                        {booking.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button 
                                variant="ghost" 
                                size="icon"
                                className="text-green-600 hover:text-green-700 hover:bg-green-50"
                                onClick={() => handleSendWhatsApp(booking)}
                                disabled={!booking.guest_phone}
                                data-testid={`whatsapp-booking-${booking.id}`}
                              >
                                <MessageCircle className="h-4 w-4" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              {booking.guest_phone ? "Send via WhatsApp" : "No phone number"}
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                        <Button 
                          variant="ghost" 
                          size="icon"
                          onClick={() => handleEdit(booking)}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button 
                          variant="ghost" 
                          size="icon"
                          className="text-destructive"
                          onClick={() => { setSelectedBooking(booking); setDeleteDialogOpen(true); }}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Card>
      )}

      {/* Delete Confirmation */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Booking</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this booking for &quot;{selectedBooking?.guest_name}&quot;? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default Bookings;
