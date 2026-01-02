import { useState, useEffect } from "react";
import { getInvoices, getBookings, createInvoice, updateInvoiceStatus, downloadInvoicePDF, getProperties } from "../lib/api";
import { sendInvoiceWhatsApp } from "../lib/whatsapp";
import { useAuth } from "../contexts/AuthContext";
import { toast } from "sonner";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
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
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "../components/ui/table";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "../components/ui/tooltip";
import { Plus, FileText, Download, Trash2, MessageCircle } from "lucide-react";

const Invoices = () => {
  const [invoices, setInvoices] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [activeProperty, setActiveProperty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [filterStatus, setFilterStatus] = useState("all");
  const { activePropertyId } = useAuth();
  const [formData, setFormData] = useState({
    booking_id: "",
    items: [{ description: "Room Accommodation", quantity: 1, amount: 0 }],
    tax_rate: 18,
    notes: "",
    include_gst: true,
    gstin: "",
    business_name: "",
    business_address: ""
  });

  useEffect(() => {
    fetchData();
  }, [activePropertyId]);

  const fetchData = async () => {
    try {
      const [invoicesRes, bookingsRes, propertiesRes] = await Promise.all([
        getInvoices(),
        getBookings(),
        getProperties()
      ]);
      setInvoices(invoicesRes.data);
      setBookings(bookingsRes.data);
      
      // Get active property info
      const activeProp = propertiesRes.data.properties?.find(p => p.id === activePropertyId);
      setActiveProperty(activeProp);
    } catch (error) {
      toast.error("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  const getBookingForInvoice = (invoiceBookingId) => {
    return bookings.find(b => b.id === invoiceBookingId);
  };

  const handleSendWhatsApp = (invoice) => {
    const booking = getBookingForInvoice(invoice.booking_id);
    const guestPhone = booking?.guest_phone;
    
    if (!guestPhone) {
      toast.error("Guest phone number not found for this invoice");
      return;
    }
    
    const propertyName = activeProperty?.name || "Your Property";
    const propertyGstin = activeProperty?.gstin;
    
    const result = sendInvoiceWhatsApp(invoice, propertyName, propertyGstin, guestPhone);
    
    if (result.success) {
      toast.success("Opening WhatsApp...");
    } else {
      toast.error(result.error || "Failed to open WhatsApp");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await createInvoice(formData);
      toast.success("Invoice created successfully");
      fetchData();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to create invoice");
    }
  };

  const handleStatusChange = async (invoiceId, newStatus) => {
    try {
      await updateInvoiceStatus(invoiceId, newStatus);
      toast.success("Invoice status updated");
      fetchData();
    } catch (error) {
      toast.error("Failed to update status");
    }
  };

  const handleDownloadPDF = async (invoice) => {
    try {
      const response = await downloadInvoicePDF(invoice.id);
      const blob = new Blob([response.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${invoice.invoice_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success("Invoice downloaded");
    } catch (error) {
      toast.error("Failed to download invoice");
    }
  };

  const resetForm = () => {
    setFormData({
      booking_id: "",
      items: [{ description: "Room Accommodation", quantity: 1, amount: 0 }],
      tax_rate: 18,
      notes: "",
      include_gst: true,
      gstin: "",
      business_name: "",
      business_address: ""
    });
  };

  const addItem = () => {
    setFormData(prev => ({
      ...prev,
      items: [...prev.items, { description: "", quantity: 1, amount: 0 }]
    }));
  };

  const removeItem = (index) => {
    setFormData(prev => ({
      ...prev,
      items: prev.items.filter((_, i) => i !== index)
    }));
  };

  const updateItem = (index, field, value) => {
    setFormData(prev => ({
      ...prev,
      items: prev.items.map((item, i) => 
        i === index ? { ...item, [field]: value } : item
      )
    }));
  };

  const handleBookingSelect = (bookingId) => {
    const booking = bookings.find(b => b.id === bookingId);
    if (booking) {
      setFormData(prev => ({
        ...prev,
        booking_id: bookingId,
        items: [{ 
          description: "Room Accommodation", 
          quantity: 1, 
          amount: booking.total_amount 
        }]
      }));
    }
  };

  const calculateSubtotal = () => {
    return formData.items.reduce((sum, item) => sum + (item.amount * item.quantity), 0);
  };

  const calculateTotal = () => {
    const subtotal = calculateSubtotal();
    if (formData.include_gst) {
      return subtotal + (subtotal * formData.tax_rate / 100);
    }
    return subtotal;
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "paid": return "bg-green-100 text-green-700";
      case "pending": return "bg-yellow-100 text-yellow-700";
      case "overdue": return "bg-red-100 text-red-700";
      case "cancelled": return "bg-gray-100 text-gray-700";
      default: return "bg-gray-100 text-gray-700";
    }
  };

  const filteredInvoices = filterStatus === "all" 
    ? invoices 
    : invoices.filter(i => i.status === filterStatus);

  const unbilledBookings = bookings.filter(
    b => b.status === "confirmed" && !invoices.some(i => i.booking_id === b.id)
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="invoices-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Invoices</h1>
          <p className="text-muted-foreground mt-1">
            Create and manage invoices
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select value={filterStatus} onValueChange={setFilterStatus}>
            <SelectTrigger className="w-[140px]">
              <SelectValue placeholder="Filter" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="paid">Paid</SelectItem>
              <SelectItem value="overdue">Overdue</SelectItem>
              <SelectItem value="cancelled">Cancelled</SelectItem>
            </SelectContent>
          </Select>
          <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button className="rounded-full gap-2" data-testid="create-invoice-btn">
                <Plus className="h-4 w-4" />
                Create Invoice
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>Create Invoice</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4 mt-4">
                <div className="space-y-2">
                  <Label>Booking</Label>
                  <Select
                    value={formData.booking_id}
                    onValueChange={handleBookingSelect}
                    required
                  >
                    <SelectTrigger data-testid="invoice-booking-select">
                      <SelectValue placeholder="Select booking" />
                    </SelectTrigger>
                    <SelectContent>
                      {unbilledBookings.length === 0 ? (
                        <SelectItem value="none" disabled>No unbilled bookings</SelectItem>
                      ) : (
                        unbilledBookings.map(booking => (
                          <SelectItem key={booking.id} value={booking.id}>
                            {booking.guest_name} - ₹{booking.total_amount}
                          </SelectItem>
                        ))
                      )}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label>Line Items</Label>
                    <Button type="button" variant="outline" size="sm" onClick={addItem}>
                      <Plus className="h-4 w-4 mr-1" />
                      Add Item
                    </Button>
                  </div>
                  <div className="space-y-3">
                    {formData.items.map((item, index) => (
                      <div key={index} className="flex gap-2 items-start">
                        <Input
                          placeholder="Description"
                          value={item.description}
                          onChange={(e) => updateItem(index, "description", e.target.value)}
                          className="flex-1"
                          required
                        />
                        <Input
                          type="number"
                          placeholder="Qty"
                          value={item.quantity}
                          onChange={(e) => updateItem(index, "quantity", parseInt(e.target.value))}
                          className="w-20"
                          min="1"
                        />
                        <Input
                          type="number"
                          placeholder="Amount"
                          value={item.amount}
                          onChange={(e) => updateItem(index, "amount", parseFloat(e.target.value))}
                          className="w-28"
                          min="0"
                          step="0.01"
                        />
                        {formData.items.length > 1 && (
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            onClick={() => removeItem(index)}
                            className="text-destructive"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="include_gst">Include GST</Label>
                      <Switch
                        id="include_gst"
                        checked={formData.include_gst}
                        onCheckedChange={(checked) => setFormData({ ...formData, include_gst: checked })}
                      />
                    </div>
                    {formData.include_gst && (
                      <div className="space-y-2">
                        <Label htmlFor="tax_rate">GST Rate (%)</Label>
                        <Input
                          id="tax_rate"
                          type="number"
                          min="0"
                          max="100"
                          step="0.1"
                          value={formData.tax_rate}
                          onChange={(e) => setFormData({ ...formData, tax_rate: parseFloat(e.target.value) })}
                        />
                        <p className="text-xs text-muted-foreground">
                          CGST: {formData.tax_rate/2}% + SGST: {formData.tax_rate/2}%
                        </p>
                      </div>
                    )}
                  </div>
                  <div className="space-y-2">
                    <Label>Total {formData.include_gst ? "(incl. GST)" : ""}</Label>
                    <div className="h-10 flex items-center px-3 bg-muted rounded-md font-bold">
                      ₹{calculateTotal().toFixed(2)}
                    </div>
                    {formData.include_gst && (
                      <p className="text-xs text-muted-foreground">
                        Subtotal: ₹{calculateSubtotal().toFixed(2)}
                      </p>
                    )}
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="notes">Notes</Label>
                  <Textarea
                    id="notes"
                    value={formData.notes}
                    onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                    placeholder="Additional notes..."
                    rows={2}
                  />
                </div>

                {/* B2B Invoice - GSTIN Section */}
                <div className="border-t pt-4 mt-4">
                  <h4 className="font-medium mb-3">Business Details (for B2B Invoice)</h4>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="gstin">GSTIN</Label>
                      <Input
                        id="gstin"
                        value={formData.gstin}
                        onChange={(e) => setFormData({ ...formData, gstin: e.target.value.toUpperCase() })}
                        placeholder="22AAAAA0000A1Z5"
                        maxLength={15}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="business_name">Business Name</Label>
                      <Input
                        id="business_name"
                        value={formData.business_name}
                        onChange={(e) => setFormData({ ...formData, business_name: e.target.value })}
                        placeholder="Company Pvt Ltd"
                      />
                    </div>
                  </div>
                  <div className="space-y-2 mt-3">
                    <Label htmlFor="business_address">Business Address</Label>
                    <Textarea
                      id="business_address"
                      value={formData.business_address}
                      onChange={(e) => setFormData({ ...formData, business_address: e.target.value })}
                      placeholder="123, Business Park, City - 400001"
                      rows={2}
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-4">
                  <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" data-testid="invoice-submit-btn">
                    Create Invoice
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Invoices Table */}
      {filteredInvoices.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <FileText className="h-16 w-16 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No invoices yet</h3>
            <p className="text-muted-foreground mb-4">Create your first invoice to get started</p>
            <Button onClick={() => setDialogOpen(true)} className="rounded-full gap-2">
              <Plus className="h-4 w-4" />
              Create Invoice
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Invoice #</TableHead>
                  <TableHead>Guest</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Due Date</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredInvoices.map((invoice) => (
                  <TableRow key={invoice.id}>
                    <TableCell className="font-medium">{invoice.invoice_number}</TableCell>
                    <TableCell>
                      <div>
                        <p className="font-medium">{invoice.guest_name}</p>
                        <p className="text-sm text-muted-foreground">{invoice.guest_email}</p>
                      </div>
                    </TableCell>
                    <TableCell className="font-semibold">₹{invoice.total.toFixed(2)}</TableCell>
                    <TableCell>
                      <Select
                        value={invoice.status}
                        onValueChange={(value) => handleStatusChange(invoice.id, value)}
                      >
                        <SelectTrigger className={`w-[110px] ${getStatusColor(invoice.status)}`}>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="pending">Pending</SelectItem>
                          <SelectItem value="paid">Paid</SelectItem>
                          <SelectItem value="overdue">Overdue</SelectItem>
                          <SelectItem value="cancelled">Cancelled</SelectItem>
                        </SelectContent>
                      </Select>
                    </TableCell>
                    <TableCell>{new Date(invoice.due_date).toLocaleDateString()}</TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button 
                                variant="ghost" 
                                size="icon"
                                className="text-green-600 hover:text-green-700 hover:bg-green-50"
                                onClick={() => handleSendWhatsApp(invoice)}
                                data-testid={`whatsapp-invoice-${invoice.id}`}
                              >
                                <MessageCircle className="h-4 w-4" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Send via WhatsApp</TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button 
                                variant="ghost" 
                                size="icon"
                                onClick={() => handleDownloadPDF(invoice)}
                                data-testid={`download-invoice-${invoice.id}`}
                              >
                                <Download className="h-4 w-4" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>Download PDF</TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Card>
      )}
    </div>
  );
};

export default Invoices;
