import { useState, useEffect } from "react";
import { getRates, getRooms, createRate, updateRate, deleteRate } from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { Switch } from "../components/ui/switch";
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
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { Plus, DollarSign, Edit, Trash2, Calendar } from "lucide-react";

const rateTypes = [
  { value: "base", label: "Base Rate" },
  { value: "seasonal", label: "Seasonal" },
  { value: "weekend", label: "Weekend" },
  { value: "special", label: "Special Event" },
];

const daysOfWeek = [
  { value: 0, label: "Mon" },
  { value: 1, label: "Tue" },
  { value: 2, label: "Wed" },
  { value: 3, label: "Thu" },
  { value: 4, label: "Fri" },
  { value: 5, label: "Sat" },
  { value: 6, label: "Sun" },
];

const Rates = () => {
  const [rates, setRates] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedRate, setSelectedRate] = useState(null);
  const [filterRoom, setFilterRoom] = useState("all");
  const [formData, setFormData] = useState({
    room_id: "",
    name: "",
    rate_type: "base",
    amount: 0,
    start_date: "",
    end_date: "",
    days_of_week: []
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [ratesRes, roomsRes] = await Promise.all([
        getRates(),
        getRooms()
      ]);
      setRates(ratesRes.data);
      setRooms(roomsRes.data);
    } catch (error) {
      toast.error("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        days_of_week: formData.days_of_week.length > 0 ? formData.days_of_week : null,
        start_date: formData.start_date || null,
        end_date: formData.end_date || null
      };

      if (selectedRate) {
        await updateRate(selectedRate.id, payload);
        toast.success("Rate updated successfully");
      } else {
        await createRate(payload);
        toast.success("Rate created successfully");
      }
      fetchData();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save rate");
    }
  };

  const handleEdit = (rate) => {
    setSelectedRate(rate);
    setFormData({
      room_id: rate.room_id,
      name: rate.name,
      rate_type: rate.rate_type,
      amount: rate.amount,
      start_date: rate.start_date || "",
      end_date: rate.end_date || "",
      days_of_week: rate.days_of_week || []
    });
    setDialogOpen(true);
  };

  const handleDelete = async () => {
    try {
      await deleteRate(selectedRate.id);
      toast.success("Rate deleted successfully");
      fetchData();
    } catch (error) {
      toast.error("Failed to delete rate");
    } finally {
      setDeleteDialogOpen(false);
      setSelectedRate(null);
    }
  };

  const handleToggleActive = async (rate) => {
    try {
      await updateRate(rate.id, { is_active: !rate.is_active });
      toast.success(rate.is_active ? "Rate deactivated" : "Rate activated");
      fetchData();
    } catch (error) {
      toast.error("Failed to update rate");
    }
  };

  const resetForm = () => {
    setSelectedRate(null);
    setFormData({
      room_id: "",
      name: "",
      rate_type: "base",
      amount: 0,
      start_date: "",
      end_date: "",
      days_of_week: []
    });
  };

  const toggleDay = (day) => {
    setFormData(prev => ({
      ...prev,
      days_of_week: prev.days_of_week.includes(day)
        ? prev.days_of_week.filter(d => d !== day)
        : [...prev.days_of_week, day]
    }));
  };

  const getRoomName = (roomId) => {
    const room = rooms.find(r => r.id === roomId);
    return room?.name || "Unknown";
  };

  const getRateTypeColor = (type) => {
    switch (type) {
      case "base": return "bg-primary/10 text-primary";
      case "seasonal": return "bg-accent/20 text-accent-foreground";
      case "weekend": return "bg-blue-100 text-blue-700";
      case "special": return "bg-purple-100 text-purple-700";
      default: return "bg-muted text-muted-foreground";
    }
  };

  const filteredRates = filterRoom === "all" 
    ? rates 
    : rates.filter(r => r.room_id === filterRoom);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="rates-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Rate Management</h1>
          <p className="text-muted-foreground mt-1">
            Manage pricing for your rooms
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={filterRoom} onValueChange={setFilterRoom}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="Filter by room" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Rooms</SelectItem>
              {rooms.map(room => (
                <SelectItem key={room.id} value={room.id}>{room.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button className="rounded-full gap-2" data-testid="add-rate-btn">
                <Plus className="h-4 w-4" />
                Add Rate
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle>{selectedRate ? "Edit Rate" : "Add New Rate"}</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4 mt-4">
                <div className="space-y-2">
                  <Label>Room</Label>
                  <Select
                    value={formData.room_id}
                    onValueChange={(value) => setFormData({ ...formData, room_id: value })}
                    required
                  >
                    <SelectTrigger data-testid="rate-room-select">
                      <SelectValue placeholder="Select room" />
                    </SelectTrigger>
                    <SelectContent>
                      {rooms.map(room => (
                        <SelectItem key={room.id} value={room.id}>{room.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="name">Rate Name</Label>
                    <Input
                      id="name"
                      value={formData.name}
                      onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                      placeholder="Summer Special"
                      required
                      data-testid="rate-name-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Rate Type</Label>
                    <Select
                      value={formData.rate_type}
                      onValueChange={(value) => setFormData({ ...formData, rate_type: value })}
                    >
                      <SelectTrigger data-testid="rate-type-select">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {rateTypes.map(type => (
                          <SelectItem key={type.value} value={type.value}>{type.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="amount">Rate Amount ($)</Label>
                  <Input
                    id="amount"
                    type="number"
                    min="0"
                    step="0.01"
                    value={formData.amount}
                    onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) })}
                    required
                    data-testid="rate-amount-input"
                  />
                </div>
                {(formData.rate_type === "seasonal" || formData.rate_type === "special") && (
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="start_date">Start Date</Label>
                      <Input
                        id="start_date"
                        type="date"
                        value={formData.start_date}
                        onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="end_date">End Date</Label>
                      <Input
                        id="end_date"
                        type="date"
                        value={formData.end_date}
                        onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
                      />
                    </div>
                  </div>
                )}
                {formData.rate_type === "weekend" && (
                  <div className="space-y-2">
                    <Label>Days of Week</Label>
                    <div className="flex flex-wrap gap-2">
                      {daysOfWeek.map(day => (
                        <Badge
                          key={day.value}
                          variant={formData.days_of_week.includes(day.value) ? "default" : "outline"}
                          className="cursor-pointer"
                          onClick={() => toggleDay(day.value)}
                        >
                          {day.label}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
                <div className="flex justify-end gap-3 pt-4">
                  <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" data-testid="rate-submit-btn">
                    {selectedRate ? "Update" : "Create"} Rate
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Rates Grid */}
      {filteredRates.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <DollarSign className="h-16 w-16 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No rates configured</h3>
            <p className="text-muted-foreground mb-4">Add rates to manage your room pricing</p>
            <Button onClick={() => setDialogOpen(true)} className="rounded-full gap-2">
              <Plus className="h-4 w-4" />
              Add Rate
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredRates.map((rate, i) => (
            <Card key={rate.id} className="card-hover animate-fade-in" style={{ animationDelay: `${i * 0.05}s` }}>
              <CardContent className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-semibold text-lg">{rate.name}</h3>
                    <p className="text-sm text-muted-foreground">{getRoomName(rate.room_id)}</p>
                  </div>
                  <Badge className={getRateTypeColor(rate.rate_type)}>
                    {rate.rate_type}
                  </Badge>
                </div>
                <div className="text-3xl font-bold text-primary mb-4">
                  ${rate.amount}
                  <span className="text-sm font-normal text-muted-foreground">/night</span>
                </div>
                {rate.start_date && rate.end_date && (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground mb-4">
                    <Calendar className="h-4 w-4" />
                    {new Date(rate.start_date).toLocaleDateString()} - {new Date(rate.end_date).toLocaleDateString()}
                  </div>
                )}
                {rate.days_of_week?.length > 0 && (
                  <div className="flex gap-1 mb-4">
                    {rate.days_of_week.map(day => (
                      <Badge key={day} variant="secondary" className="text-xs">
                        {daysOfWeek.find(d => d.value === day)?.label}
                      </Badge>
                    ))}
                  </div>
                )}
                <div className="flex items-center justify-between pt-4 border-t">
                  <div className="flex items-center gap-2">
                    <Switch
                      checked={rate.is_active}
                      onCheckedChange={() => handleToggleActive(rate)}
                    />
                    <span className="text-sm text-muted-foreground">
                      {rate.is_active ? "Active" : "Inactive"}
                    </span>
                  </div>
                  <div className="flex gap-1">
                    <Button 
                      variant="ghost" 
                      size="icon"
                      onClick={() => handleEdit(rate)}
                    >
                      <Edit className="h-4 w-4" />
                    </Button>
                    <Button 
                      variant="ghost" 
                      size="icon"
                      className="text-destructive"
                      onClick={() => { setSelectedRate(rate); setDeleteDialogOpen(true); }}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Delete Confirmation */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Rate</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete "{selectedRate?.name}"? This action cannot be undone.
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

export default Rates;
