(define (domain crane-blocks-c1)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t)
                       (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t))
                 (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t)
                       (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t))
                 (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below)
                       (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below))
                 (holding ?c ?b) (clear ?below))
  )

  (:action pick-up-from-block-heavy
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below)
                       (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below))
                 (holding ?c ?b) (clear ?below))
  )

  (:action put-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t))
                       (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t)
                 (not (holding ?c ?b)) (table-full ?t))
  )

  (:action put-on-flagged-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t))
                       (flagged ?t) (not (heavy ?b)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t)
                 (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (holding ?c ?b) (clear ?below)
                       (not (marked ?below)) (not (sealed ?b)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?below)
                 (not (clear ?below)) (not (holding ?c ?b)))
  )
)
