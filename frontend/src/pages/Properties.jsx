import { useState, useEffect } from "react";
import { getProperties, createProperty, updateProperty, deleteProperty } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "../components/ui/dialog";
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
import { Plus, Building2, MapPin, Phone, Mail, Clock, Edit2, Trash2, Star, Crown } from "lucide-react";
import { Link } from "react-router-dom";

const Properties = () => {
  const [properties, setProperties] = useState([]);
  const [propertiesInfo, setPropertiesInfo] = useState({ limit: 1, can_add_more: false });
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingProperty, setEditingProperty] = useState(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState(null);
  const { user, activePropertyId, switchProperty } = useAuth();
  
  const [formData, setFormData] = useState({
    name: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
    phone: "",
    email: "",
    gstin: "",
    check_in_time: "14:00",
    check_out_time: "11:00"
  });

  const isPro = user?.subscription_plan === "professional";

  useEffect(() => {
    fetchProperties();
  }, []);

  const fetchProperties = async () => {
    try {
      const response = await getProperties();
      setProperties(response.data.properties);
      setPropertiesInfo({
        limit: response.data.limit,
        can_add_more: response.data.can_add_more
      });
    } catch (error) {
      toast.error("Failed to load properties");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingProperty) {
        await updateProperty(editingProperty.id, formData);
        toast.success("Property updated successfully");
      } else {
        await createProperty(formData);
        toast.success("Property created successfully");
      }
      fetchProperties();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save property");
    }
  };

  const handleDelete = async (propertyId) => {
    try {
      await deleteProperty(propertyId);
      toast.success("Property deleted successfully");
      fetchProperties();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to delete property");
    }
    setDeleteConfirmId(null);
  };

  const handleSetActive = async (propertyId) => {
    try {
      await switchProperty(propertyId);
      toast.success("Switched to property");
      fetchProperties();
    } catch (error) {
      toast.error("Failed to switch property");
    }
  };

  const openEditDialog = (property) => {
    setEditingProperty(property);
    setFormData({
      name: property.name || "",
      address: property.address || "",
      city: property.city || "",
      state: property.state || "",
      pincode: property.pincode || "",
      phone: property.phone || "",
      email: property.email || "",
      gstin: property.gstin || "",
      check_in_time: property.check_in_time || "14:00",
      check_out_time: property.check_out_time || "11:00"
    });
    setDialogOpen(true);
  };

  const resetForm = () => {
    setEditingProperty(null);
    setFormData({
      name: "",
      address: "",
      city: "",
      state: "",
      pincode: "",
      phone: "",
      email: "",
      gstin: "",
      check_in_time: "14:00",
      check_out_time: "11:00"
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
    <div className="space-y-6" data-testid="properties-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Properties</h1>
          <p className="text-muted-foreground mt-1">
            Manage your properties {propertiesInfo.limit === -1 ? "(unlimited)" : `(${properties.length}/${propertiesInfo.limit})`}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {!isPro && (
            <Link to="/subscription">
              <Button variant="outline" className="gap-2">
                <Crown className="h-4 w-4 text-yellow-500" />
                Upgrade for Multi-Property
              </Button>
            </Link>
          )}
          <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button 
                className="rounded-full gap-2" 
                disabled={!propertiesInfo.can_add_more}
                data-testid="add-property-btn"
              >
                <Plus className="h-4 w-4" />
                Add Property
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle>{editingProperty ? "Edit Property" : "Add New Property"}</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4 mt-4">
                <div className="space-y-2">
                  <Label htmlFor="name">Property Name *</Label>
                  <Input
                    id="name"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="Sunset Villa"
                    required
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="phone">Phone</Label>
                    <Input
                      id="phone"
                      value={formData.phone}
                      onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                      placeholder="+91 98765 43210"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="email">Email</Label>
                    <Input
                      id="email"
                      type="email"
                      value={formData.email}
                      onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                      placeholder="contact@property.com"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="address">Address</Label>
                  <Input
                    id="address"
                    value={formData.address}
                    onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                    placeholder="123, Beach Road"
                  />
                </div>

                <div className="grid grid-cols-3 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="city">City</Label>
                    <Input
                      id="city"
                      value={formData.city}
                      onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                      placeholder="Goa"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="state">State</Label>
                    <Input
                      id="state"
                      value={formData.state}
                      onChange={(e) => setFormData({ ...formData, state: e.target.value })}
                      placeholder="Goa"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="pincode">Pincode</Label>
                    <Input
                      id="pincode"
                      value={formData.pincode}
                      onChange={(e) => setFormData({ ...formData, pincode: e.target.value })}
                      placeholder="403001"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="gstin">GSTIN (for invoices)</Label>
                  <Input
                    id="gstin"
                    value={formData.gstin}
                    onChange={(e) => setFormData({ ...formData, gstin: e.target.value.toUpperCase() })}
                    placeholder="22AAAAA0000A1Z5"
                    maxLength={15}
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="check_in_time">Check-in Time</Label>
                    <Input
                      id="check_in_time"
                      type="time"
                      value={formData.check_in_time}
                      onChange={(e) => setFormData({ ...formData, check_in_time: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="check_out_time">Check-out Time</Label>
                    <Input
                      id="check_out_time"
                      type="time"
                      value={formData.check_out_time}
                      onChange={(e) => setFormData({ ...formData, check_out_time: e.target.value })}
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-4">
                  <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" data-testid="property-submit-btn">
                    {editingProperty ? "Update" : "Create"} Property
                  </Button>
                </div>
              </form>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Upgrade Banner for Basic users */}
      {!isPro && properties.length >= propertiesInfo.limit && (
        <Card className="bg-gradient-to-r from-yellow-50 to-orange-50 border-yellow-200">
          <CardContent className="p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Crown className="h-6 w-6 text-yellow-600" />
              <div>
                <p className="font-medium text-yellow-800">Unlock Multi-Property Management</p>
                <p className="text-sm text-yellow-700">
                  Upgrade to Professional to manage unlimited properties from one dashboard.
                </p>
              </div>
            </div>
            <Link to="/subscription">
              <Button className="bg-yellow-600 hover:bg-yellow-700">
                Upgrade Now
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* Properties Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {properties.map((property) => (
          <Card 
            key={property.id} 
            className={`relative overflow-hidden transition-all ${
              activePropertyId === property.id ? "ring-2 ring-primary" : ""
            }`}
          >
            {activePropertyId === property.id && (
              <div className="absolute top-0 right-0 bg-primary text-primary-foreground text-xs font-semibold px-3 py-1 rounded-bl-lg">
                Active
              </div>
            )}
            {property.is_default && (
              <div className="absolute top-0 left-0 bg-yellow-500 text-white text-xs font-semibold px-2 py-1 rounded-br-lg flex items-center gap-1">
                <Star className="h-3 w-3" fill="currentColor" />
                Default
              </div>
            )}
            <CardHeader className="pb-3">
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-primary" />
                {property.name}
              </CardTitle>
              {(property.city || property.state) && (
                <CardDescription className="flex items-center gap-1">
                  <MapPin className="h-3 w-3" />
                  {[property.city, property.state].filter(Boolean).join(", ")}
                </CardDescription>
              )}
            </CardHeader>
            <CardContent className="space-y-3">
              {property.address && (
                <p className="text-sm text-muted-foreground">{property.address}</p>
              )}
              
              <div className="flex flex-wrap gap-2 text-xs">
                {property.phone && (
                  <Badge variant="secondary" className="gap-1">
                    <Phone className="h-3 w-3" />
                    {property.phone}
                  </Badge>
                )}
                {property.email && (
                  <Badge variant="secondary" className="gap-1">
                    <Mail className="h-3 w-3" />
                    {property.email}
                  </Badge>
                )}
              </div>

              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" />
                Check-in: {property.check_in_time} | Check-out: {property.check_out_time}
              </div>

              <div className="flex items-center gap-2 pt-2 border-t">
                {activePropertyId !== property.id && (
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="flex-1"
                    onClick={() => handleSetActive(property.id)}
                    data-testid={`switch-property-${property.id}`}
                  >
                    Switch to This
                  </Button>
                )}
                <Button 
                  variant="ghost" 
                  size="icon"
                  onClick={() => openEditDialog(property)}
                  data-testid={`edit-property-${property.id}`}
                >
                  <Edit2 className="h-4 w-4" />
                </Button>
                {properties.length > 1 && (
                  <Button 
                    variant="ghost" 
                    size="icon"
                    className="text-destructive hover:text-destructive"
                    onClick={() => setDeleteConfirmId(property.id)}
                    data-testid={`delete-property-${property.id}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Delete Confirmation */}
      <AlertDialog open={!!deleteConfirmId} onOpenChange={() => setDeleteConfirmId(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Property?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete this property and all its data including rooms, bookings, and invoices. This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={() => handleDelete(deleteConfirmId)}
            >
              Delete Property
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default Properties;
