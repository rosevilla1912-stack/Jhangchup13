import { useState, useEffect } from "react";
import { getOTAConnections, createOTAConnection, updateOTAConnection, deleteOTAConnection, syncOTAConnection, getCalendarExportToken } from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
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
import { Plus, Link2, RefreshCw, Trash2, Check, AlertCircle, Copy, Calendar, CheckCircle } from "lucide-react";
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
  const [calendarUrl, setCalendarUrl] = useState("");
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [formData, setFormData] = useState({
    platform: "",
    api_key: "",
    property_id: "",
    is_active: true
  });

  useEffect(() => {
    fetchConnections();
    fetchCalendarUrl();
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

  const fetchCalendarUrl = async () => {
    setCalendarLoading(true);
    try {
      const response = await getCalendarExportToken();
      setCalendarUrl(response.data.calendar_url);
    } catch (error) {
      console.error("Failed to get calendar URL");
    } finally {
      setCalendarLoading(false);
    }
  };

  const copyCalendarUrl = async () => {
    try {
      await navigator.clipboard.writeText(calendarUrl);
      setCopied(true);
      toast.success("Calendar link copied to clipboard!");
      setTimeout(() => setCopied(false), 3000);
    } catch (error) {
      toast.error("Failed to copy link");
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
            Share your calendar with booking platforms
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

      {/* Calendar Link Card - Primary Feature */}
      <Card className="border-primary/20 bg-gradient-to-br from-primary/5 to-transparent">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
              <Calendar className="h-6 w-6 text-primary" />
            </div>
            <div>
              <CardTitle>Calendar Sync Link (iCal)</CardTitle>
              <CardDescription>
                Copy this link and paste it into any OTA platform's calendar import
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-2">
            <Input
              value={calendarUrl}
              readOnly
              placeholder={calendarLoading ? "Loading..." : "Calendar URL will appear here"}
              className="font-mono text-sm bg-muted/50"
              data-testid="calendar-url-input"
            />
            <Button
              onClick={copyCalendarUrl}
              disabled={!calendarUrl || calendarLoading}
              className="gap-2 min-w-[120px]"
              data-testid="copy-calendar-btn"
            >
              {copied ? (
                <>
                  <CheckCircle className="h-4 w-4" />
                  Copied!
                </>
              ) : (
                <>
                  <Copy className="h-4 w-4" />
                  Copy Link
                </>
              )}
            </Button>
          </div>
          
          <div className="bg-muted/50 rounded-lg p-4">
            <h4 className="font-medium mb-2">How to use:</h4>
            <ol className="text-sm text-muted-foreground space-y-2">
              <li className="flex items-start gap-2">
                <span className="bg-primary/10 text-primary rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold flex-shrink-0">1</span>
                <span>Copy the calendar link above</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="bg-primary/10 text-primary rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold flex-shrink-0">2</span>
                <span>Go to your OTA platform (Airbnb, Booking.com, etc.)</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="bg-primary/10 text-primary rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold flex-shrink-0">3</span>
                <span>Find "Calendar Sync" or "Import Calendar" in settings</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="bg-primary/10 text-primary rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold flex-shrink-0">4</span>
                <span>Paste the link and save - your bookings will sync automatically!</span>
              </li>
            </ol>
          </div>

          <div className="flex flex-wrap gap-2">
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with Airbnb
            </Badge>
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with Booking.com
            </Badge>
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with VRBO
            </Badge>
            <Badge variant="secondary" className="gap-1">
              <Check className="h-3 w-3" />
              Works with Google Calendar
            </Badge>
          </div>
        </CardContent>
      </Card>

      {/* Info Banner */}
      <Card className="bg-accent/10 border-accent/20">
        <CardContent className="p-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="h-5 w-5 text-accent mt-0.5" />
            <div>
              <p className="font-medium">Optional: Direct API Integration</p>
              <p className="text-sm text-muted-foreground mt-1">
                For real-time two-way sync, you can also connect using API keys from each platform below. 
                The calendar link above works without any API keys.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Connections Grid */}
      {connections.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12">
            <Link2 className="h-12 w-12 text-muted-foreground/50 mb-4" />
            <h3 className="text-lg font-semibold mb-2">No API connections yet</h3>
            <p className="text-muted-foreground mb-4 text-center max-w-md">
              You can use the calendar link above, or add API connections for real-time sync
            </p>
            <Button onClick={() => setDialogOpen(true)} variant="outline" className="rounded-full gap-2">
              <Plus className="h-4 w-4" />
              Add API Connection
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          <h2 className="text-lg font-semibold">API Connections</h2>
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
                  <p className="text-muted-foreground mb-3">Add more API connections</p>
                  <Button variant="outline" onClick={() => setDialogOpen(true)} className="rounded-full">
                    <Plus className="h-4 w-4 mr-1" />
                    Add Platform
                  </Button>
                </CardContent>
              </Card>
            )}
          </div>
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
