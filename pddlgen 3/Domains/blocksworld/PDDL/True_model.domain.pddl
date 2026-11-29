(define (domain blocks-complex)
  (:requirements :strips :typing :negative-preconditions)

  (:types
    block table crane - object
  )

  (:predicates
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (clear ?b - block)
    (holding ?c - crane ?b - block)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (table-full ?t - table)
  )

  ;; Pick up a light block from another block
  (:action pickup-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and
      (handempty ?c)
      (clear ?b)
      (on ?b ?under)
      (not (heavy ?b))
    )
    :effect (and
      (not (handempty ?c))
      (holding ?c ?b)
      (not (clear ?b))
      (not (on ?b ?under))
      (clear ?under)
    )
  )

  ;; Pick up a heavy block from another block (requires heavy-capable crane)
  (:action pickup-heavy-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and
      (handempty ?c)
      (clear ?b)
      (on ?b ?under)
      (heavy ?b)
      (heavy-capable ?c)
    )
    :effect (and
      (not (handempty ?c))
      (holding ?c ?b)
      (not (clear ?b))
      (not (on ?b ?under))
      (clear ?under)
    )
  )

  ;; Pick up a light block from a table
  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (clear ?b)
      (ontable ?b ?t)
      (not (heavy ?b))
    )
    :effect (and
      (not (handempty ?c))
      (holding ?c ?b)
      (not (clear ?b))
      (not (ontable ?b ?t))
      (not (table-full ?t))
    )
  )

  ;; Pick up a heavy block from a table (requires heavy-capable crane)
  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (clear ?b)
      (ontable ?b ?t)
      (heavy ?b)
      (heavy-capable ?c)
    )
    :effect (and
      (not (handempty ?c))
      (holding ?c ?b)
      (not (clear ?b))
      (not (ontable ?b ?t))
      (not (table-full ?t))
    )
  )

  ;; Stack a held block onto another block
  (:action stack
    :parameters (?c - crane ?b - block ?target - block)
    :precondition (and
      (holding ?c ?b)
      (clear ?target)
    )
    :effect (and
      (handempty ?c)
      (not (holding ?c ?b))
      (clear ?b)
      (not (clear ?target))
      (on ?b ?target)
    )
  )

  ;; Put down a held block onto a table (table must not be full)
  (:action putdown
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (holding ?c ?b)
      (not (table-full ?t))
    )
    :effect (and
      (handempty ?c)
      (not (holding ?c ?b))
      (clear ?b)
      (ontable ?b ?t)
    )
  )
)