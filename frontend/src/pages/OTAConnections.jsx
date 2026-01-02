import { useState, useEffect } from "react";
import { getOTAConnections, createOTAConnection, updateOTAConnection, deleteOTAConnection, syncOTAConnection } from "../lib/api";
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
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { Plus, Link2, RefreshCw, Trash2, ExternalLink, Check, AlertCircle } from "lucide-react";
import { FaAirbnb } from "react-icons/fa";
import { SiExpedia, SiTripadvisor } from "react-icons/si";
import { MdHotel, MdFlight, MdTravelExplore } from "react-icons/md";

const platforms = [
  { id: "airbnb", name: "Airbnb", icon: FaAirbnb, color: "text-rose-500" },
  { id: "booking", name: "Booking.com", icon: MdHotel, color: "text-blue-600" },
  { id: "makemytrip", name: "MakeMyTrip", icon: MdFlight, color: "text-red-500" },
  { id: "agoda", name: "Agoda", icon: MdTravelExplore, color: "text-purple-600" },
  { id: "expedia", name: "Expedia", icon: SiExpedia, color: "text-yellow-600" },
  { id: "tripadvisor", name: "TripAdvisor", icon: SiTripadvisor, color: "text-green-600" },
];

const OTAConnections = () => {
  const [connections, setConnections] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [selectedConnection, setSelectedConnection] = useState(null);
  const [syncing, setSyncing] = useState(null);
  const [formData, setFormData] = useState({
    platform: "",
    api_key: "",
    property_id: "",
    is_active: true
  });

  useEffect(() => {
    fetchConnections();
  }, []);

  const fetchConnections = async () => {
    try {
      const response = await getOTAConnections();
      setConnections(response.data);
    } catch (error) {
      toast.error("Failed to load OTA connections");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (selectedConnection) {
        await updateOTAConnection(selectedConnection.id, formData);
        toast.success("Connection updated successfully");
      } else {
        await createOTAConnection(formData);
        toast.success("Connection added successfully");
      }
      fetchConnections();
      setDialogOpen(false);
      resetForm();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to save connection");
    }
  };

  const handleSync = async (connection) => {
    setSyncing(connection.id);
    try {
      await syncOTAConnection(connection.id);
      toast.success(`Synced with ${connection.platform}`);
      fetchConnections();
    } catch (error) {
      toast.error("Sync failed");
    } finally {
      setSyncing(null);
    }
  };

  const handleDelete = async () => {
    try {
      await deleteOTAConnection(selectedConnection.id);
      toast.success("Connection removed");
      fetchConnections();
    } catch (error) {
      toast.error("Failed to remove connection");
    } finally {
      setDeleteDialogOpen(false);
      setSelectedConnection(null);
    }
  };

  const handleToggleActive = async (connection) => {
    try {
      await updateOTAConnection(connection.id, { 
        ...connection, 
        is_active: !connection.is_active 
      });
      toast.success(connection.is_active ? "Connection paused" : "Connection activated");
      fetchConnections();
    } catch (error) {
      toast.error("Failed to update connection");
    }
  };

  const resetForm = () => {
    setSelectedConnection(null);
    setFormData({
      platform: "",
      api_key: "",
      property_id: "",
      is_active: true
    });
  };

  const handleEdit = (connection) => {
    setSelectedConnection(connection);
    setFormData({
      platform: connection.platform,
      api_key: connection.api_key || "",
      property_id: connection.property_id || "",
      is_active: connection.is_active
    });
    setDialogOpen(true);
  };

  const getPlatformInfo = (platformId) => {
    return platforms.find(p => p.id === platformId) || { name: platformId, icon: Link2, color: "text-muted-foreground" };
  };

  const connectedPlatforms = connections.map(c => c.platform);
  const availablePlatforms = platforms.filter(p => !connectedPlatforms.includes(p.id));

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="ota-connections-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">OTA Connections</h1>
          <p className="text-muted-foreground mt-1">
            Connect to booking platforms to sync your listings
          </p>
        </div>
        <Dialog open={dialogOpen} onOpenChange={(open) => { setDialogOpen(open); if (!open) resetForm(); }}>
          <DialogTrigger asChild>
            <Button className="rounded-full gap-2" data-testid="add-ota-btn" disabled={availablePlatforms.length === 0}>
              <Plus className="h-4 w-4" />
              Connect Platform
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>{selectedConnection ? "Edit Connection" : "Connect Platform"}</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4 mt-4">
              {!selectedConnection && (
                <div className="space-y-2">
                  <Label>Platform</Label>
                  <div className="grid grid-cols-2 gap-3">
                    {availablePlatforms.map(platform => {
                      const Icon = platform.icon;
                      return (
                        <button
                          key={platform.id}
                          type="button"
                          onClick={() => setFormData({ ...formData, platform: platform.id })}
                          className={`p-4 rounded-lg border-2 transition-all ${
                            formData.platform === platform.id 
                              ? "border-primary bg-primary/5" 
                              : "border-border hover:border-muted-foreground"
                          }`}
                        >
                          <Icon className={`h-8 w-8 mx-auto mb-2 ${platform.color}`} />
                          <p className="text-sm font-medium">{platform.name}</p>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}
              <div className="space-y-2">
                <Label htmlFor="api_key">API Key (Optional)</Label>
                <Input
                  id="api_key"
                  type="password"
                  value={formData.api_key}
                  onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                  placeholder="Enter API key"
                  data-testid="ota-api-key-input"
                />
                <p className="text-xs text-muted-foreground">
                  API keys enable real-time synchronization
                </p>
              </div>
              <div className="space-y-2">
                <Label htmlFor="property_id">Property ID (Optional)</Label>
                <Input
                  id="property_id"
                  value={formData.property_id}
                  onChange={(e) => setFormData({ ...formData, property_id: e.target.value })}
                  placeholder="Your listing ID on the platform"
                />
              </div>
              <div className="flex justify-end gap-3 pt-4">
                <Button type="button" variant="outline" onClick={() => setDialogOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={!selectedConnection && !formData.platform} data-testid="ota-submit-btn">
                  {selectedConnection ? "Update" : "Connect"}
                </Button>
              </div>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Info Banner */}
      <Card className="bg-accent/10 border-accent/20">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-accent mt-0.5" />
            <div>
              <p className="font-medium">About OTA Connections</p>
              <p className="text-sm text-muted-foreground mt-1">
                Real OTA integrations require partner API access from each platform. 
                This interface is ready for integration - add your API credentials when available.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Connections Grid */}
      {connections.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Link2 className="h-16 w-16 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No platforms connected</h3>
            <p className="text-muted-foreground mb-4 text-center max-w-md">
              Connect your property to OTA platforms to manage all your listings from one place
            </p>
            <Button onClick={() => setDialogOpen(true)} className="rounded-full gap-2">
              <Plus className="h-4 w-4" />
              Connect Platform
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {connections.map((connection) => {
            const platform = getPlatformInfo(connection.platform);
            const Icon = platform.icon;
            return (
              <Card key={connection.id} className="card-hover">
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className={`w-12 h-12 rounded-xl bg-muted flex items-center justify-center`}>
                        <Icon className={`h-6 w-6 ${platform.color}`} />
                      </div>
                      <div>
                        <h3 className="font-semibold text-lg">{platform.name}</h3>
                        <div className="flex items-center gap-2 mt-1">
                          {connection.status === "connected" ? (
                            <Badge className="bg-green-100 text-green-700 gap-1">
                              <Check className="h-3 w-3" />
                              Connected
                            </Badge>
                          ) : (
                            <Badge variant="secondary">Pending Setup</Badge>
                          )}
                        </div>
                      </div>
                    </div>
                    <Switch
                      checked={connection.is_active}
                      onCheckedChange={() => handleToggleActive(connection)}
                    />
                  </div>

                  {connection.property_id && (
                    <p className="text-sm text-muted-foreground mb-4">
                      Property ID: {connection.property_id}
                    </p>
                  )}

                  {connection.last_sync && (
                    <p className="text-xs text-muted-foreground mb-4">
                      Last synced: {new Date(connection.last_sync).toLocaleString()}
                    </p>
                  )}

                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="flex-1"
                      onClick={() => handleSync(connection)}
                      disabled={syncing === connection.id}
                    >
                      <RefreshCw className={`h-4 w-4 mr-1 ${syncing === connection.id ? 'animate-spin' : ''}`} />
                      Sync
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleEdit(connection)}
                    >
                      Edit
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-destructive"
                      onClick={() => { setSelectedConnection(connection); setDeleteDialogOpen(true); }}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}

          {/* Add More Platforms */}
          {availablePlatforms.length > 0 && (
            <Card className="border-dashed">
              <CardContent className="flex flex-col items-center justify-center py-12">
                <Link2 className="h-10 w-10 text-muted-foreground/50 mb-3" />
                <p className="text-muted-foreground mb-3">Connect more platforms</p>
                <Button variant="outline" onClick={() => setDialogOpen(true)} className="rounded-full">
                  <Plus className="h-4 w-4 mr-1" />
                  Add Platform
                </Button>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Delete Confirmation */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Connection</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to disconnect from {getPlatformInfo(selectedConnection?.platform).name}? 
              You can reconnect anytime.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete} className="bg-destructive text-destructive-foreground">
              Remove
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
};

export default OTAConnections;
