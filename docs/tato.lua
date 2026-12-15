---@meta

-- Lua Language Server declarations for the Script.cpp, Motion.cpp and
-- Services.cpp binding groups under source/Scripting/.
-- Editor use only. Loading this file at runtime would replace the bindings.

---Optional global callback. Runs once when a fresh scene is ready.
function start() end

---Optional global callback. Runs before components, animation and physics.
---@param dt number Fixed simulation step in seconds (1/60).
function update(dt) end

---Optional global callback. Submit text and rectangles here after scene rendering.
function draw() end

---Optional callback called once by --simulate after its final tick.
---Return only the game state needed for assertions. Keep this function pure.
---@return table<string, boolean|number|string>
function snapshot() end

---@class TatoAnimation
---@field clip string Empty when no clip is playing.
---@field time number Current clip time in seconds.
---@field duration number Clip length in seconds.
---@field paused boolean
---@field finished boolean True when a non-looping clip reaches the end.

---The engine installs this table after evaluating the scene script.
---Use it inside callbacks and functions they invoke.
---@class Tato
tato = {}

---Check a case-sensitive entity name before a lookup that might fail.
---@param name string
---@return boolean
function tato.exists(name) end

---Copy appearance, rotation, scale, attachment, body settings and current playback.
---The new entity starts visible. An unknown prototype raises an error.
---@param prototype string Existing entity name.
---@param name string New unique name.
---@param x number
---@param y number
---@param z number
---@return boolean created
---@return string|nil reason Only returned on failure.
function tato.spawn(prototype, name, x, y, z) end

---Immediately remove the named entity and its body.
---@param name string
function tato.remove(name) end

---World position in meters, joint-local offset for attachments or sprite center in drawable pixels.
---@param name string
---@return number x
---@return number y
---@return number z
function tato.position(name) end

---Set the entity position and move any attached body, preserving velocity.
---For a joint attachment, set the local offset from the joint.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_position(name, x, y, z) end

---Read the orientation as Euler angles in degrees. Attachments use joint-local axes.
---@param name string
---@return number x
---@return number y
---@return number z
function tato.rotation(name) end

---Rotate the entity and its body using Euler angles in degrees.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_rotation(name, x, y, z) end

---Set positive visual scale. Existing colliders keep their size.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.set_scale(name, x, y, z) end

---Set the tint on a visual. Color channels normally range from 0 to 1.
---@param name string
---@param r number
---@param g number
---@param b number
---@param a? number Defaults to 1.
function tato.set_color(name, r, g, b, a) end

---Toggle rendering. Components and physics keep running.
---@param name string
---@param visible boolean
function tato.set_visible(name, visible) end

---Set a one-based texture sheet frame, counting across each row.
---Automatic playback continues from this frame if the sheet has a positive fps.
---@param name string
---@param frame integer
function tato.set_frame(name, frame) end

---Return a copy of the embedded clip names in import order, empty without clips.
---@param name string
---@return string[]
function tato.clips(name) end

---List all rig nodes in depth-first order including the root, empty without a rig.
---@param name string
---@return string[]
function tato.joints(name) end

---Restart a clip at zero and unpause. A fade blends from the displayed pose.
---@param name string
---@param clip? string Case-sensitive name. Omit or pass an empty string for the first clip.
---@param loop? boolean Defaults to true.
---@param speed? number Nonnegative playback rate. Defaults to 1.
---@param fadeSeconds? number Nonnegative transition time. Defaults to 0.
---@return boolean started False for missing clips, negative speed or negative fade.
function tato.animate(name, clip, loop, speed, fadeSeconds) end

---Read a snapshot of this entity's playback. Time and duration are zero without a clip.
---@param name string
---@return TatoAnimation
function tato.animation(name) end

---Pause or resume both clip playback and any fade.
---@param name string
---@param paused boolean
function tato.pause_animation(name, paused) end

---Clamp to the clip bounds, cancel any fade and sample immediately, even while paused.
---@param name string
---@param seconds number
function tato.seek_animation(name, seconds) end

---Return the world-space joint origin or nil for a missing or ambiguous joint or unavailable pose.
---@param name string
---@param joint string Case-sensitive node name.
---@return number|nil x
---@return number|nil y
---@return number|nil z
function tato.joint_position(name, joint) end

---Linear velocity in meters per second. Zero for static or absent bodies.
---@param name string
---@return number vx
---@return number vy
---@return number vz
function tato.velocity(name) end

---Set the linear velocity of a dynamic body in meters per second.
---@param name string
---@param vx number
---@param vy number
---@param vz number
function tato.set_velocity(name, vx, vy, vz) end

---Apply an impulse in newton-seconds at a dynamic body's center of mass.
---@param name string
---@param x number
---@param y number
---@param z number
function tato.impulse(name, x, y, z) end

---Check the current overlap of two bodies, including sensors.
---@param first string Entity name.
---@param second string Entity name.
---@return boolean touching False for identical entities or missing bodies.
function tato.touching(first, second) end

---Read the scene's gravity in meters per second squared.
---@return number x
---@return number y
---@return number z
function tato.gravity() end

---Change the scene's gravity in meters per second squared.
---@param x number
---@param y number
---@param z number
function tato.set_gravity(x, y, z) end

---Cast a segment from (x, y, z) through displacement (dx, dy, dz).
---A hit returns five values. A miss returns only nil.
---@param x number
---@param y number
---@param z number
---@param dx number
---@param dy number
---@param dz number
---@param ignore? string Entity to exclude.
---@return string|nil name Closest hit entity.
---@return number|nil hitX
---@return number|nil hitY
---@return number|nil hitZ
---@return number|nil fraction Distance along the segment from 0 to 1.
function tato.raycast(x, y, z, dx, dy, dz, ignore) end

---Set the camera pose. Keep the viewing direction independent of camera up.
---@param eyeX number
---@param eyeY number
---@param eyeZ number
---@param targetX number
---@param targetY number
---@param targetZ number
---@param orthoHeight? number Omit to retain projection, 0 for perspective, positive for orthographic.
function tato.set_camera(eyeX, eyeY, eyeZ, targetX, targetY, targetZ, orthoHeight) end

---Project a world point into drawable pixels. Returns only nil outside the camera view.
---Projection does not check occlusion.
---@param x number
---@param y number
---@param z number
---@return number|nil screenX
---@return number|nil screenY
function tato.project(x, y, z) end

---Update an existing point light in the scene's environment.lights array.
---@param index integer One-based light index.
---@param x number
---@param y number
---@param z number
---@param r number Nonnegative.
---@param g number Nonnegative.
---@param b number Nonnegative.
---@param intensity number Nonnegative.
---@param radius number Positive radius in meters.
function tato.set_light(index, x, y, z, r, g, b, intensity, radius) end

---Set the nonzero direction from the scene toward the sun and its radiance.
---@param dx number
---@param dy number
---@param dz number
---@param r number Nonnegative.
---@param g number Nonnegative.
---@param b number Nonnegative.
---@param intensity number Nonnegative.
function tato.set_sun(dx, dy, dz, r, g, b, intensity) end

---Emit one fading cube in meters or a screen-space square in drawable pixels.
---The scene holds at most 4096 live particles across both spaces.
---@param x number
---@param y number
---@param z number
---@param vx number Units per second.
---@param vy number Units per second.
---@param vz number Units per second.
---@param r number
---@param g number
---@param b number
---@param a number
---@param size number Positive side length.
---@param seconds number Positive lifetime.
---@param screenSpace? boolean Defaults to false.
function tato.emit(x, y, z, vx, vy, vz, r, g, b, a, size, seconds, screenSpace) end

---Remove all active particles in this scene.
function tato.clear_particles() end

---Check whether a key or button is held.
---@param key string SDL scancode name, Mouse1/2/3 or Pad:button.
---@return boolean
function tato.down(key) end

---True during the first simulation tick after a press. Read in update().
---@param key string SDL scancode name, Mouse1/2/3 or Pad:button.
---@return boolean
function tato.pressed(key) end

---Read a controller axis. Sticks range from -1 to 1, triggers from 0 to 1.
---@param name "leftx"|"lefty"|"rightx"|"righty"|"lefttrigger"|"righttrigger"
---@return number
function tato.axis(name) end

---Cursor position in drawable pixels from the top left.
---@return number x
---@return number y
function tato.mouse() end

---Drawable size in physical pixels.
---@return number width
---@return number height
function tato.size() end

---True when the browser game is using on-screen controls. False on desktop and in simulations.
---@return boolean
function tato.touch_controls() end

---Omit all coordinates for ordinary playback or supply all three for spatial audio.
---@overload fun(file: string, volume?: number, loop?: boolean): integer
---@param file string Project-relative audio file.
---@param volume number|nil Linear gain from 0 to 1. Defaults to 1.
---@param loop boolean|nil Defaults to false.
---@param x number
---@param y number
---@param z number
---@return integer handle Positive on success or zero on failure.
function tato.play(file, volume, loop, x, y, z) end

---Play a named cue from assets/sounds.json. Supply all three coordinates for spatial audio.
---@overload fun(name: string): integer
---@param name string
---@param x number
---@param y number
---@param z number
---@return integer handle Positive on success or zero on failure.
function tato.cue(name, x, y, z) end

---Stop a sound. Unknown handles are ignored.
---@param handle integer
function tato.stop(handle) end

---Update a spatial sound's world position.
---@param handle integer
---@param x number
---@param y number
---@param z number
function tato.move_sound(handle, x, y, z) end

---Pause or resume a voice without resetting its position.
---@param handle integer
---@param paused boolean
---@return boolean success
function tato.pause_sound(handle, paused) end

---Ramp a voice's fade multiplier. Zero silences the voice while playback continues.
---@param handle integer
---@param gain number 0 to 1.
---@param seconds number 0 to 3600.
---@return boolean success
function tato.fade(handle, gain, seconds) end

---Set bus gain for active and future voices. Persists across scene changes.
---@param bus "sfx"|"music"|"ambient"|"ui"|"voice"
---@param gain number 0 to 1.
---@return boolean success
function tato.bus_volume(bus, gain) end

---Set master gain.
---@param gain number Clamped to 0 through 1.
function tato.volume(gain) end

---Synchronously save a string in per-user storage for this application.
---@param slot string Case-insensitive, 1 to 64 ASCII letters, digits, underscores or hyphens.
---@param value string Up to 4 MiB, including an empty string.
---@return boolean success
function tato.save(slot, value) end

---Read a slot, falling back to its previous valid copy.
---@param slot string
---@return string|nil value Nil for an invalid, missing or unreadable slot.
function tato.load(slot) end

---Select a language from the manifest. Unknown codes leave it unchanged.
---@param code string
function tato.language(code) end

---Look up an English source string. Missing translations return the source.
---@param source string
---@return string
function tato.translate(source) end

---Submit white overlay text in draw() only. The origin is the top left.
---@param x number Drawable pixels.
---@param y number Drawable pixels.
---@param message string
---@param pixels? number Font height in drawable pixels, 1 to 512. Omit for the UI default.
function tato.text(x, y, message, pixels) end

---Draw a filled overlay rectangle in draw() only. RGBA channels range from 0 to 1.
---@param x number Left edge in drawable pixels.
---@param y number Top edge in drawable pixels.
---@param width number
---@param height number
---@param r number
---@param g number
---@param b number
---@param a number
function tato.rect(x, y, width, height, r, g, b, a) end

---Request a scene change between frames. The last request wins.
---@param file string Project-relative path to a scene JSON file.
function tato.load_scene(file) end

---Request shutdown. Return from the callback to give control back to the engine.
function tato.quit() end
