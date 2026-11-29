(define (domain household-robot-test)

  (:requirements :strips :typing :negative-preconditions)

  (:types
    food utensil container - smallobjects
    appliance smallobjects  - object
    surface
  )

  (:predicates

    ;; Robot state
    (handempty)
    (holding ?o - object)

    ;; Object locations
    (on ?o - object ?s - surface)
    (in ?o - smallobjects ?c - container)

    ;; Container states
    (open ?c - container)
    (closed ?c - container)

    ;; Food states
    (sliced ?f - food)
    (cooked ?f - food)

    ;; Object properties
    (clean ?o - object)

    ;; Appliance states
    (powered-on ?a - appliance)

    ;; Surface availability
    (clear ?s - surface)
  )

  ;;==========================================================
  ;; Pick up an object from a surface
  ;;==========================================================

  (:action pickup-from-surface

    :parameters (?o - object ?s - surface)

    :precondition (and
      (handempty)
      (on ?o ?s)
      (not (clear ?s))
    )

    :effect (and
      (holding ?o)
      (not (handempty))
      (not (on ?o ?s))
      (clear ?s)
    )
  )

  ;;==========================================================
  ;; Place object on a surface
  ;;==========================================================

  (:action put-on-surface

    :parameters (?o - object ?s - surface)

    :precondition (and
      (holding ?o)
      (clear ?s)
    )

    :effect (and
      (handempty)
      (on ?o ?s)
      (not (holding ?o))
      (not (clear ?s))
    )
  )

  ;;==========================================================
  ;; Remove object from container
  ;;==========================================================

  (:action pickup-from-container

    :parameters (?o - smallobjects ?c - container)

    :precondition (and
      (handempty)
      (open ?c)
      (in ?o ?c)
    )

    :effect (and
      (holding ?o)
      (not (handempty))
      (not (in ?o ?c))
    )
  )

  ;;==========================================================
  ;; Put object into container
  ;;==========================================================

  (:action put-into-container

    :parameters (?o - smallobjects ?c - container)

    :precondition (and
      (holding ?o)
      (open ?c)
    )

    :effect (and
      (handempty)
      (in ?o ?c)
      (not (holding ?o))
    )
  )

  ;;==========================================================
  ;; Open container
  ;;==========================================================

  (:action open-container

    :parameters (?c - container)

    :precondition (and
      (closed ?c)
      (handempty)
    )

    :effect (and
      (open ?c)
      (not (closed ?c))
    )
  )

  ;;==========================================================
  ;; Close container
  ;;==========================================================

  (:action close-container

    :parameters (?c - container)

    :precondition (and
      (open ?c)
      (handempty)
    )

    :effect (and
      (closed ?c)
      (not (open ?c))
    )
  )

  ;;==========================================================
  ;; Slice food using knife (a utensil)
  ;;==========================================================

  (:action slice

    :parameters (?f - food ?u - utensil ?s - surface)

    :precondition (and
      (holding ?u)
      (on ?f ?s)
      (not (sliced ?f))
    )

    :effect (and
      (sliced ?f)
    )
  )

  ;;==========================================================
  ;; Cook food
  ;;==========================================================

  (:action cook

    :parameters (?f - food ?a - appliance)

    :precondition (and
      (sliced ?f)
      (powered-on ?a)
      (holding ?f)
    )

    :effect (and
      (cooked ?f)
    )
  )

  ;;==========================================================
  ;; Clean object
  ;;==========================================================

  (:action clean-object

    :parameters (?o - object)

    :precondition (and
      (holding ?o)
      (not (clean ?o))
    )

    :effect (and
      (clean ?o)
    )
  )

  ;;==========================================================
  ;; Turn appliance on
  ;;==========================================================

  (:action turn-on

    :parameters (?a - appliance)

    :precondition (and
      (handempty)
      (not (powered-on ?a))
    )

    :effect (and
      (powered-on ?a)
    )
  )

  ;;==========================================================
  ;; Turn appliance off
  ;;==========================================================

  (:action turn-off

    :parameters (?a - appliance)

    :precondition (and
      (powered-on ?a)
      (handempty)
    )

    :effect (and
      (not (powered-on ?a))
    )
  )

)
